#!/usr/bin/env python3
"""Orchestration diagnosis for runs 50311916911 / 50310039993, produced by run 50313408717.

Reads ONLY committed/public raw captures written BEFORE the freeze (disclosed in
evaluation/OPERATIONAL_RESUME_50313408717_HYPOTHESIS_V1.json) plus pinned local
git state and the origin/main workflow (recorded, never edited). The job-logs
endpoint was NOT available (HTTP 403 'Must have admin rights to Repository');
no log line is quoted and the cause statements say so explicitly. No GitHub
state is written; no credential byte is read or written here; no gate file is
produced; .github/** is recorded, never edited.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50313408717"
DIAGNOSED = "50311916911"
PREDECESSOR = "50310039993"
SNAP_HEAD = "83caba14112015e3ec2360b024bbe2f8cbc9e650"
PREDECESSOR_SNAP = "0beab34b86ce605b9f37e7d5da1384e7b319ef82"
PRIOR_RESUME = "d213f98d7490195651af945f4576b1657e592cc4"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json"
CAP = REPO / f"results/evaluation/orchestration/{DIAGNOSED}_github_api"
CAP_PRED = REPO / f"results/evaluation/orchestration/{PREDECESSOR}_github_api"
TEAM_JOB = 155192135626
AUDIT_JOB = 155197018581
INTEGRATE_JOB = 155197018543
RESILIENCE_JOB = 155197016986
PRED_TEAM_JOB = 155185721694
PRED_AUDIT_JOB = 155191081907
PRED_RESILIENCE_JOB = 155191777294
PRED_INTEGRATE_JOB = 155191778689


def sha_path(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sh(*args: str) -> str:
    return subprocess.check_output(list(args), cwd=REPO, text=True,
                                   stderr=subprocess.DEVNULL).strip()


def git_bytes(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def steps_of(job: dict) -> list[dict]:
    return [{"number": s["number"], "name": s["name"],
             "conclusion": s["conclusion"]} for s in job.get("steps", [])]


def run_block(rec: dict) -> dict:
    return {
        "run_id": rec["id"],
        "name": rec.get("name"),
        "status": rec.get("status"),
        "conclusion": rec.get("conclusion"),
        "attempt": rec.get("run_attempt"),
        "event": rec.get("event"),
        "head_sha": (rec.get("head_sha") or "")[:40],
        "created_at": rec.get("created_at"),
        "updated_at": rec.get("updated_at"),
        "url": rec.get("html_url"),
    }


def job_block(job: dict | None) -> dict | None:
    if job is None:
        return None
    return {
        "id": job["id"],
        "name": job["name"],
        "status": job["status"],
        "conclusion": job["conclusion"],
        "started_at": job.get("started_at"),
        "completed_at": job.get("completed_at"),
        "steps": steps_of(job),
    }


def main() -> int:
    cap_manifest = json.loads((CAP / "MANIFEST.json").read_text())
    cap_pred_manifest = json.loads((CAP_PRED / "MANIFEST.json").read_text())
    run_rec = json.loads((CAP / f"run_{DIAGNOSED}.json").read_text())
    jobs_rec = json.loads((CAP / f"jobs_{DIAGNOSED}.json").read_text())
    pred_run = json.loads((CAP_PRED / f"run_{PREDECESSOR}.json").read_text())
    pred_jobs_rec = json.loads((CAP_PRED / f"jobs_{PREDECESSOR}.json").read_text())

    jobs = {j["id"]: j for j in jobs_rec.get("jobs", [])}
    pred_jobs = {j["id"]: j for j in pred_jobs_rec.get("jobs", [])}
    team_job = jobs.get(TEAM_JOB)
    audit_job = jobs.get(AUDIT_JOB)
    integrate_job = jobs.get(INTEGRATE_JOB)
    resilience_job = jobs.get(RESILIENCE_JOB)
    pred_team = pred_jobs.get(PRED_TEAM_JOB)
    pred_audit = pred_jobs.get(PRED_AUDIT_JOB)

    team_step9 = next((s for s in team_job["steps"] if s["number"] == 9), None) if team_job else None
    team_step10 = next((s for s in team_job["steps"] if s["number"] == 10), None) if team_job else None
    pred_audit_step5 = next((s for s in pred_audit["steps"] if s["number"] == 5), None) if pred_audit else None
    pred_audit_skipped = [s for s in pred_audit["steps"] if s["conclusion"] == "skipped"] if pred_audit else []

    # Snapshot delta computed from pinned commits (read-only git).
    delta_lines = sh("git", "diff", "--name-status", PRIOR_RESUME, SNAP_HEAD).splitlines()
    delta = []
    for ln in delta_lines:
        status, path = ln.split("\t", 1)
        blob = git_bytes("show", f"{SNAP_HEAD}:{path}")
        delta.append({"status": status, "path": path, "sha256": hashlib.sha256(blob).hexdigest()})
    delta2 = subprocess.check_output(
        ["git", "diff", "--name-status", PRIOR_RESUME, SNAP_HEAD], cwd=REPO, text=True).splitlines()
    delta_stable = sorted(delta_lines) == sorted(delta2)
    delta_by_path = {d["path"]: d for d in delta}

    commit_83 = sh("git", "show", "-s", "--format=%H|%an|%ae|%ad|%s", "--date=iso-strict", SNAP_HEAD)
    commit_0b = sh("git", "show", "-s", "--format=%H|%an|%ae|%ad|%s", "--date=iso-strict", PREDECESSOR_SNAP)
    parent_of_83 = sh("git", "rev-parse", f"{SNAP_HEAD}^")
    parent_of_0b = sh("git", "rev-parse", f"{PREDECESSOR_SNAP}^")

    # Promotion state (read-only).
    try:
        team_ref = sh("git", "ls-remote", "origin",
                      f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team").split("\t")[0]
    except Exception:
        team_ref = None
    try:
        audit_ref = sh("git", "ls-remote", "origin",
                       f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/audit").split("\t")[0]
    except Exception:
        audit_ref = None
    try:
        pred_audit_ref = sh("git", "ls-remote", "origin",
                            f"refs/heads/cycle/core/evaluation/{PREDECESSOR}/audit").split("\t")[0]
    except Exception:
        pred_audit_ref = None
    try:
        lab_eval = sh("git", "ls-remote", "origin",
                      "refs/heads/lab/evaluation").split("\t")[0] or None
    except Exception:
        lab_eval = None
    accepts_diag = subprocess.check_output(
        ["git", "log", "--all", "--format=%H %s", f"--grep=^accept evaluation cycle {DIAGNOSED}"],
        cwd=REPO, text=True).strip()
    accepts_pred = subprocess.check_output(
        ["git", "log", "--all", "--format=%H %s", f"--grep=^accept evaluation cycle {PREDECESSOR}"],
        cwd=REPO, text=True).strip()

    # Contamination artifacts (bytes preserved; read only).
    contam = []
    for rel in (f"reports/audit/evaluation/CYCLE_{DIAGNOSED}.md",
                f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json"):
        p = REPO / rel
        exists = p.exists()
        b = p.read_bytes() if exists else b""
        item = {"path": rel, "exists": exists,
                "sha256": hashlib.sha256(b).hexdigest() if exists else None,
                "bytes": len(b),
                "in_snapshot_delta": rel in delta_by_path,
                "in_lane_write_scope": False}
        if exists:
            text = b.decode("utf-8", errors="replace")
            if rel.endswith(".md"):
                for i, line in enumerate(text.splitlines(), 1):
                    if line.startswith("**Auditor:**"):
                        item["claimed_auditor_line"] = {"line_no": i, "text": line.strip()}
                    if "no audit gate is self-authored" in line:
                        item["self_authored_gate_claim_line"] = {"line_no": i, "text": line.strip()}
            else:
                try:
                    gj = json.loads(b)
                    item["gate"] = gj.get("gate")
                    item["safe_to_integrate"] = gj.get("safe_to_integrate")
                    item["required_fixes"] = gj.get("required_fixes")
                except Exception:
                    pass
        contam.append(item)
    contam_by_path = {c["path"]: c for c in contam}

    gate_path = REPO / f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json"
    gate_exists = gate_path.exists()

    # Workflow facts (origin/main control-plane file, read only).
    wf_rel = ".github/workflows/core-lane.yml"
    wf_sha = hashlib.sha256(git_bytes("show", f"origin/main:{wf_rel}")).hexdigest()
    wf_text = git_bytes("show", f"origin/main:{wf_rel}").decode("utf-8", errors="replace")
    wf_write_scope_exit_3 = "lane crossed protected scope" in wf_text and "exit 3" in wf_text
    wf_persist_always = "if: always()" in wf_text
    wf_audit_needs_team = "needs: team" in wf_text

    record = {
        "schema": "lex-evaluation-orchestration-diagnosis/3",
        "run_id": RUN,
        "diagnosed_run_id": DIAGNOSED,
        "predecessor_diagnosed_run_id": PREDECESSOR,
        "direction_version": 68,
        "lane": "evaluation",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "supersedes": (f"results/evaluation/operational_resume_{DIAGNOSED}/diagnosis_{DIAGNOSED}.json "
                       "(none exists; run " + DIAGNOSED + " failed before promotion); the prior "
                       f"diagnosis of record remains results/evaluation/operational_resume_50302597722/"
                       f"diagnosis_50302597722.json and is not overwritten"),
        "evidence_class": (
            "ESTABLISHED from the public unauthenticated GitHub REST run/jobs records captured before "
            "this run's freeze, plus the committed git snapshot/commit diff, plus the origin/main "
            "workflow text. JOB LOG BODIES ARE UNAVAILABLE: the job-logs endpoint returned HTTP 403 "
            "'Must have admin rights to Repository'; no log line is quoted. Where a cause is not "
            "directly named by an accessible record it is labelled INFERRED, never ESTABLISHED."),
        "captures": {
            "diagnosed": {
                "dir": f"results/evaluation/orchestration/{DIAGNOSED}_github_api/",
                "manifest": f"results/evaluation/orchestration/{DIAGNOSED}_github_api/MANIFEST.json",
                "manifest_sha256": sha_path(CAP / "MANIFEST.json"),
                "run_record_sha256": sha_path(CAP / f"run_{DIAGNOSED}.json"),
                "jobs_sha256": sha_path(CAP / f"jobs_{DIAGNOSED}.json"),
                "auth": cap_manifest.get("auth"),
                "written_before_this_runs_freeze": True,
                "disclosed_in": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json pre_freeze_probes_disclosed",
                "job_logs_endpoint": cap_manifest.get("job_logs_endpoint"),
            },
            "predecessor": {
                "dir": f"results/evaluation/orchestration/{PREDECESSOR}_github_api/",
                "manifest": f"results/evaluation/orchestration/{PREDECESSOR}_github_api/MANIFEST.json",
                "manifest_sha256": sha_path(CAP_PRED / "MANIFEST.json"),
                "run_record_sha256": sha_path(CAP_PRED / f"run_{PREDECESSOR}.json"),
                "jobs_sha256": sha_path(CAP_PRED / f"jobs_{PREDECESSOR}.json"),
                "auth": cap_pred_manifest.get("auth"),
                "written_before_this_runs_freeze": True,
                "job_logs_endpoint": cap_pred_manifest.get("job_logs_endpoint"),
            },
        },
        "run_record": run_block(run_rec),
        "jobs": {
            "team": job_block(team_job),
            "audit": job_block(audit_job),
            "integrate": job_block(integrate_job),
            "resilience": job_block(resilience_job),
        },
        "failing_step_evidence": {
            "job_id": TEAM_JOB,
            "job_name": team_job["name"] if team_job else None,
            "job_conclusion": team_job["conclusion"] if team_job else None,
            "step": team_step9,
            "step_after_failure": team_step10,
            "step_after_failure_conclusion": team_step10["conclusion"] if team_step10 else None,
            "step_after_failure_note": (
                "The 'Persist team snapshot' step runs with `if: always()` and concluded success, so the "
                "working tree (including the two out-of-scope audit paths) was committed as 83caba14 even "
                "though the preceding write-scope gate concluded failure."),
            "log_body_available": False,
            "log_body_limitation": (
                "HTTP 403 'Must have admin rights to Repository' on the public job-logs endpoint; no log "
                "body or exit code line is quoted; the failing step name/conclusion comes from the REST "
                "jobs JSON."),
            "root_cause_statement": (
                "Run 50311916911's team job exited with conclusion failure at step 9 'Enforce lane write "
                "scope'. The only committed change carried by its persisted snapshot commit 83caba14 over "
                "its base 0beab34b is two added files outside the evaluation team allow-list: "
                "reports/audit/evaluation/CYCLE_50311916911.md and "
                "results/audit/evaluation/CYCLE_50311916911_GATE.json. The workflow's write-scope step "
                "runs `git status --porcelain -uall` and exits 3 on any path outside evaluation/**, "
                "tests/evaluation/**, results/evaluation/**, reports/evaluation/**, data/evaluation/** and "
                "state/evaluation.json; the two audit-namespace paths are therefore an out-of-scope "
                "producer write that trips that step. Audit job 155197018581 and integration job "
                "155197018543 were skipped because audit is gated on needs: team; resilience job "
                "155197016986 succeeded and dispatched this operational resume."),
            "root_cause_evidence_class": (
                "ESTABLISHED_FROM_PUBLIC_REST_STEP_RECORD_AND_COMMITTED_SNAPSHOT_DIFF_ONLY_WITH_LOG_BODY_"
                "UNAVAILABLE"),
            "exact_exit_code_in_log": None,
            "out_of_scope_paths_in_snapshot_delta": [
                d["path"] for d in delta
                if not (d["path"] in ("state/evaluation.json",)
                        or d["path"].startswith(("evaluation/", "tests/evaluation/",
                                                 "results/evaluation/", "reports/evaluation/",
                                                 "data/evaluation/")))
            ],
        },
        "predecessor_failure_evidence": {
            "run_id": PREDECESSOR,
            "run_record": run_block(pred_run),
            "team_job": job_block(pred_team),
            "audit_job": job_block(pred_audit),
            "audit_failing_step": pred_audit_step5,
            "audit_steps_skipped": pred_audit_skipped,
            "resilience_job": job_block(pred_jobs.get(PRED_RESILIENCE_JOB)),
            "integrate_job": job_block(pred_jobs.get(PRED_INTEGRATE_JOB)),
            "log_body_available": False,
            "cause": ("INFERRED, not ESTABLISHED: the audit job concluded failure at step 5 'Independent "
                      "audit' (steps 6/7 skipped; no audit branch, no gate file and no accept commit were "
                      "produced). The job-log endpoint returned HTTP 403, so the failure line is "
                      "unavailable; a free-usage-quota cause is suggested only by the predecessor's 3/3 "
                      "quota census and is labelled INFERRED here, not adopted as fact."),
            "cause_evidence_class": "INFERRED_NO_LOG_ACCESS",
            "defect_class": "OPERATIONAL / CONTROL-PLANE (no accessible log to establish the exact cause)",
        },
        "snapshot_delta": {
            "from_commit": PRIOR_RESUME,
            "to_commit": SNAP_HEAD,
            "parent_of_snapshot_head": parent_of_83,
            "parent_matches_predecessor_snapshot": parent_of_83 == PREDECESSOR_SNAP,
            "parent_of_predecessor_snapshot": parent_of_0b,
            "parent_matches_prior_operational_resume": parent_of_0b == PRIOR_RESUME,
            "recomputed_twice_stable": delta_stable,
            "paths": delta,
            "commit_50311916911": commit_83,
            "commit_50310039993": commit_0b,
            "interpretation": (
                "83caba14 adds exactly the two out-of-scope audit artifacts and nothing else; 0beab34b "
                "(run 50310039993) adds reports/evaluation/lane_report.md and rewrites "
                "state/evaluation.json compact. Every other path at 83caba14 is inherited unchanged "
                "from d213f98d (verified in snapshot_verification.json)."),
            "provenance_anomaly": (
                "reports/evaluation/lane_report.md (added by 0beab34b, authored 14:06:26Z) and the "
                "compact state/evaluation.json both claim Generated/generated_at_utc "
                "2026-12-18T14:20:00Z, which postdates the commit that added them (14:06:26Z), the "
                "predecessor run's completion (14:08:14Z), and the snapshot commit 83caba14 (14:16:01Z). "
                "The cause is not established from accessible records; recorded as a provenance anomaly "
                "and preserved, not edited."),
        },
        "producer_defects": [
            {
                "id": "PD1_OUT_OF_LANE_AUDIT_ARTIFACTS",
                "run_id": DIAGNOSED,
                "description": ("Producer wrote reports/audit/evaluation/CYCLE_50311916911.md and "
                                "results/audit/evaluation/CYCLE_50311916911_GATE.json, both outside the "
                                "evaluation team write scope, causing workflow step 9 to conclude failure; "
                                "step 10 persisted the tree anyway under if: always()."),
                "evidence_class": "ESTABLISHED from REST step record + committed snapshot delta + workflow text",
            },
            {
                "id": "PD2_STATE_CLOBBER_AND_TWIN_DIVERGENCE",
                "run_id": PREDECESSOR,
                "description": ("0beab34b replaced the 241-key additive state/evaluation.json (sha256 "
                                "a66a8e60...) with a 15-key compact summary (sha256 37d2aa92...) while "
                                "leaving evaluation/state/evaluation.json at the 241-key baseline, losing "
                                "231 top-level keys and breaking twin parity. Repaired additively by this "
                                "run from the byte-intact twin; the compact summary is preserved under a "
                                "namespaced key."),
                "evidence_class": "ESTABLISHED from committed blob diff",
            },
        ],
        "contamination_quarantine": {
            "status": "INVALID_PRODUCER_AUTHORED_SELF_AUDIT",
            "artifacts": contam,
            "evidence": {
                "snapshot_commit_author": commit_83,
                "claimed_auditor": contam_by_path[f"reports/audit/evaluation/CYCLE_{DIAGNOSED}.md"].get(
                    "claimed_auditor_line"),
                "self_authored_gate_claim": contam_by_path[f"reports/audit/evaluation/CYCLE_{DIAGNOSED}.md"].get(
                    "self_authored_gate_claim_line"),
                "gate_payload": {k: contam_by_path.get(
                    f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json", {}).get(k)
                    for k in ("gate", "safe_to_integrate", "required_fixes")},
                "audit_branch_exists": bool(audit_ref),
                "audit_job_ran": bool(audit_job and audit_job.get("conclusion") not in (None, "skipped")),
                "audit_job_conclusion": audit_job.get("conclusion") if audit_job else None,
                "accept_commit_absent": not bool(accepts_diag),
                "lab_evaluation_head": lab_eval,
                "lab_evaluation_head_unchanged_since_40265377500": bool(
                    lab_eval and lab_eval.startswith("84ad0cee")),
                "predecessor_audit_branch_exists": bool(pred_audit_ref),
                "predecessor_accept_commit_absent": not bool(accepts_pred),
            },
            "ruling": (
                "The two artifacts were authored by the producer-side commit 83caba14 (author "
                "lex-evaluation-team), while the report claims an independent auditor model and claims "
                "'no audit gate is self-authored'; the audit job for run 50311916911 was skipped, no "
                "audit branch exists, no accept commit exists, and origin/lab/evaluation is unchanged. "
                "Therefore they are NOT an independent audit and confer no gate credit. Their bytes are "
                "preserved unmodified (the lane may not delete or edit audit-namespace files); they are "
                "quarantined in lane records and must never be cited as a gate or as accepted evidence. "
                "Any numeric overlap with the accepted 68.json measurement is provenance-contaminated "
                "and not adopted."),
            "required_next_independent_audit_gate": (
                f"results/audit/evaluation/CYCLE_{RUN}_GATE.json (to be authored only by an independent "
                "auditor of run " + RUN + ")"),
            "preserved_bytes_untouched": True,
            "adopted_as_gate_or_evidence": False,
        },
        "promotion_evidence": {
            "audit_gate_path": f"results/audit/evaluation/CYCLE_{DIAGNOSED}_GATE.json",
            "audit_gate_exists": gate_exists,
            "audit_gate_is_valid_independent_gate": False,
            "team_ref": f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/team",
            "team_ref_head": team_ref,
            "audit_ref": f"refs/heads/cycle/core/evaluation/{DIAGNOSED}/audit",
            "audit_ref_exists": bool(audit_ref),
            "accept_commit_search": accepts_diag or "NONE",
            "accept_commit_absent": not bool(accepts_diag),
            "predecessor_audit_ref_exists": bool(pred_audit_ref),
            "predecessor_accept_commit_absent": not bool(accepts_pred),
            "lab_evaluation_head": lab_eval,
            "lab_evaluation_head_unchanged": bool(lab_eval and lab_eval.startswith("84ad0cee")),
            "both_halves_of_requirement_4_satisfied": False,
            "reading": (
                "Neither half of the promotion contract exists for run 50311916911: no audit branch, "
                "no accept commit, and the only gate-shaped file is the invalid producer-authored "
                "artifact. origin/lab/evaluation is unchanged at 84ad0cee."),
        },
        "workflow_recorded_not_edited": {
            "path": wf_rel,
            "source_ref": "origin/main",
            "sha256": wf_sha,
            "write_scope_exit_3": wf_write_scope_exit_3,
            "persist_snapshot_if_always": wf_persist_always,
            "audit_needs_team": wf_audit_needs_team,
            "edited_by_this_run": False,
        },
        "defect_class": (
            "OPERATIONAL / CONTROL-PLANE (factory-wide requirement 20) plus a PRODUCER SCOPE VIOLATION "
            "(out-of-lane audit artifact authored by the team job). NOT an audit verdict, NOT a product "
            "defect, NOT a human-gate problem."),
        "producer_side_finding": (
            "The failing run is not a product or measurement failure: steps 1-8 (including 'Run lane "
            "cycle' and 'Validate active MVP producer state') concluded success; the failure is the "
            "write-scope scope gate reacting to producer-authored audit-namespace artifacts, followed by "
            "an if: always() snapshot persist. Separately, run 50310039993's compact state rewrite was a "
            "state-integrity defect that this run repairs additively."),
        "what_this_is_not": [
            "not an audit verdict: no independent audit ran for run 50311916911; its audit job was skipped",
            "not a gate: the producer-authored gate file is invalid and quarantined",
            "not a product defect: no product code or measurement is implicated",
            "not a model-quality judgement: no model output was inspected",
            "not a GitHub state change: the captures were public unauthenticated GETs; no GitHub state was written",
            "not a frozen/rubric edit: .github/** is recorded only",
        ],
        "scope": "diagnosis, quarantine and preservation only; no re-dispatch, no gate authoring, no .github/** edit",
        "claim_ceiling": (
            "Operational-resume diagnosis of one lane dispatch chain from public REST step records and "
            "committed git bytes. Job logs were unavailable (HTTP 403). No retrieval measurement, no "
            "frozen-bar result, no serve verdict, no packet admission, no human decision."),
        "posture": {"human_gate_ready": False, "machine_gate_ready": False, "packet_admitted": False,
                    "ready_for_owner_session": False, "owner_decision_required": False},
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "team_conclusion": record["jobs"]["team"]["conclusion"],
        "failing_step": team_step9,
        "after_step": team_step10,
        "audit_conclusion": record["jobs"]["audit"]["conclusion"],
        "delta_paths": [d["path"] for d in delta],
        "out_of_scope_paths": record["failing_step_evidence"]["out_of_scope_paths_in_snapshot_delta"],
        "contamination_status": record["contamination_quarantine"]["status"],
        "promotion_absent": record["promotion_evidence"]["both_halves_of_requirement_4_satisfied"] is False,
    }, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
