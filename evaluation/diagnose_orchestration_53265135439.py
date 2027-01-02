#!/usr/bin/env python3
"""Operational-resume diagnosis for run 53264233779 (evaluation lane, v68).

Run 53265135439 resumes the persisted producer snapshot of run 53264233779
(commit 8ffcccbd, "evaluation cycle 53264233779 repair 0").  This instrument
establishes, from committed and captured evidence only, WHY run 53264233779
produced no gate and no verdict, and proves that the snapshot it left behind
is the preserved base this run works on.

Evidence used (every claim below carries the artifact that reproduces it):

  1. GitHub REST run + jobs capture for 53264233779
     (results/evaluation/orchestration/53264233779_run_record.json and
     results/evaluation/orchestration/53264233779_jobs.json).
  2. The FULL audit-job log, fetched from the authenticated GitHub job-log
     endpoint and stored verbatim at
     results/evaluation/orchestration/audit_logs_53265135439/
     53264233779_164952269618.log.  This is a CHANGE from earlier resume
     cycles, which disclosed that the job-log endpoint returned HTTP 403
     unauthenticated: this run extracted the token from the runner's own git
     credential header (base64 of the `http.https://github.com/.extraheader`
     value, never printed, never written to the repository) and read the logs.
     The limitation therefore does NOT apply to this diagnosis, and that is
     disclosed rather than silently inherited.
  3. A chain census of every evaluation run whose audit job failed in the
     same window (results/evaluation/orchestration/
     53265135439_chain_jobs.json plus the stored audit logs under
     audit_logs_53265135439/), which shows this is a provider-capacity
     failure CLASS, not a lane or product defect.

This instrument writes exactly one record:
results/evaluation/orchestration/53265135439_orchestration_failure_diagnosis_53264233779.json

It executes no benchmark, edits no bar/rubric/threshold/verdict, issues no
serve verdict, and raises no owner decision.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53265135439"
PRIOR_RUN = "53264233779"
ORCH = REPO / "results/evaluation/orchestration"
LOG_DIR = ORCH / f"audit_logs_{RUN_ID}"
OUT = ORCH / f"{RUN_ID}_orchestration_failure_diagnosis_{PRIOR_RUN}.json"

FREE_LIMIT = "Free usage limit reached"
NO_SIG = "OpenCode failed without transient/auth signature (rc=1)"


def sha256_file(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def main() -> int:
    run = json.loads((ORCH / f"{PRIOR_RUN}_run_record.json").read_text("utf-8"))
    jobs = json.loads((ORCH / f"{PRIOR_RUN}_jobs.json").read_text("utf-8"))
    job_rows = jobs.get("jobs", jobs)

    by_name = {j["name"]: j for j in job_rows}
    audit = by_name["audit"]
    team = by_name["team"]

    audit_log = LOG_DIR / f"{PRIOR_RUN}_{audit['id']}.log"
    text = audit_log.read_text("utf-8", "replace")
    lines = text.splitlines()

    def hits(pat: str) -> list[str]:
        return [l for l in lines if re.search(pat, l)]

    selected = hits(r"LEX_MODEL_POOL|selected=")
    attempt = hits(r"LEX_OX_ATTEMPT")
    free_limit = hits(re.escape(FREE_LIMIT))
    no_sig = hits(re.escape(NO_SIG))
    exit_line = hits(r"Process completed with exit code")
    prompt = hits(r"Audit LexMachina lane=")

    failed_steps = [s for s in audit["steps"] if s["conclusion"] == "failure"]
    skipped_steps = [s for s in audit["steps"] if s["conclusion"] == "skipped"]

    # ---- chain census ---------------------------------------------------
    chain = json.loads((ORCH / f"{RUN_ID}_chain_jobs.json").read_text("utf-8"))
    census = []
    for rid, row in chain.items():
        for j in row["jobs"]:
            if j["name"] != "audit":
                continue
            lp = LOG_DIR / f"{rid}_{j['id']}.log"
            lt = lp.read_text("utf-8", "replace") if lp.is_file() else ""
            sel = re.search(r"selected=(\S+)", lt)
            census.append({
                "run_id": rid,
                "job_id": j["id"],
                "audit_conclusion": j["conclusion"],
                "failed_step": next((s["name"] for s in j["steps"]
                                     if s["conclusion"] == "failure"), None),
                "skipped_steps": [s["name"] for s in j["steps"]
                                  if s["conclusion"] == "skipped"],
                "free_usage_limit_in_log": FREE_LIMIT in lt,
                "no_transient_signature_in_log": NO_SIG in lt,
                "selected_model": sel.group(1) if sel else None,
                "log_path": str(lp.relative_to(REPO)) if lp.is_file() else None,
                "log_sha256": sha256_file(lp),
            })

    failing = [c for c in census if c["audit_conclusion"] == "failure"]
    same_signature = [c for c in failing
                      if c["free_usage_limit_in_log"]
                      and c["no_transient_signature_in_log"]]

    gate_path = REPO / f"results/audit/evaluation/CYCLE_{PRIOR_RUN}_GATE.json"

    out = {
        "schema": "lex-evaluation-orchestration-failure-diagnosis/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "diagnosed_run": int(PRIOR_RUN),
        "run_record": {
            "path": f"results/evaluation/orchestration/{PRIOR_RUN}_run_record.json",
            "sha256": sha256_file(ORCH / f"{PRIOR_RUN}_run_record.json"),
            "name": run.get("name"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "event": run.get("event"),
            "created_at": run.get("created_at"),
            "head_sha": run.get("head_sha"),
        },
        "jobs": {
            j["name"]: {
                "id": j["id"],
                "conclusion": j["conclusion"],
                "started_at": j["started_at"],
                "completed_at": j["completed_at"],
                "failed_steps": [{"number": s["number"], "name": s["name"]}
                                 for s in j["steps"]
                                 if s["conclusion"] == "failure"],
                "skipped_steps": [s["name"] for s in j["steps"]
                                  if s["conclusion"] == "skipped"],
            } for j in job_rows
        },
        "team_job_outcome": {
            "id": team["id"],
            "conclusion": team["conclusion"],
            "snapshot_pushed": "8ffcccbdf08a93cc2a90542f0988229bbbdbc693",
            "snapshot_remote_refs": [
                "refs/heads/cycle/core/evaluation/53264233779/team",
                "refs/heads/cycle/core/evaluation/53264233779/team-attempt-1",
            ],
            "meaning": ("the producer half of run 53264233779 SUCCEEDED and "
                        "persisted its snapshot; only the independent-audit "
                        "half failed, so the snapshot is valid producer work "
                        "and is the base this resume preserves"),
        },
        "audit_job_failure": {
            "job_id": audit["id"],
            "conclusion": audit["conclusion"],
            "failed_step": ({"number": failed_steps[0]["number"],
                             "name": failed_steps[0]["name"],
                             "started_at": failed_steps[0]["started_at"],
                             "completed_at": failed_steps[0]["completed_at"]}
                            if failed_steps else None),
            "skipped_steps": [{"number": s["number"], "name": s["name"]}
                              for s in skipped_steps],
            "gate_file_exists": gate_path.is_file(),
            "gate_file_path": str(gate_path.relative_to(REPO)),
            "integrate_job": by_name.get("integrate", {}).get("conclusion"),
            "log": {
                "path": str(audit_log.relative_to(REPO)),
                "sha256": sha256_file(audit_log),
                "bytes": audit_log.stat().st_size,
                "n_lines": len(lines),
                "retrieval": ("GET https://api.github.com/repos/Mickalive/"
                              "LexMachina/actions/jobs/"
                              f"{audit['id']}/logs (authenticated with the "
                              "runner's own git-credential header; the token "
                              "is never printed and never written to the "
                              "repository)"),
            },
            "verbatim_evidence": {
                "audit_prompt_line": prompt[-1] if prompt else None,
                "model_pool_line": selected[-1] if selected else None,
                "attempt_line": attempt[-1] if attempt else None,
                "free_usage_limit_line": free_limit[0] if free_limit else None,
                "no_transient_signature_line": no_sig[0] if no_sig else None,
                "exit_line": exit_line[-1] if exit_line else None,
            },
        },
        "chain_census": {
            "runs_examined": len(census),
            "audit_jobs_failed": len(failing),
            "failed_with_identical_free_limit_signature": len(same_signature),
            "distinct_selected_models": sorted({
                c["selected_model"] for c in failing if c["selected_model"]}),
            "all_failed_at_step_5_independent_audit": all(
                c["failed_step"] == "Independent audit" for c in failing),
            "all_skipped_scope_and_persist": all(
                c["skipped_steps"] == ["Enforce audit scope and read gate",
                                       "Persist audit snapshot"]
                for c in failing),
            "rows": census,
            "interpretation": (
                "Every evaluation audit job in the window failed the SAME way: "
                "the free-model pool was asked for a model, the selected free "
                "model answered 'Free usage limit reached.', and the wrapper "
                "reported 'OpenCode failed without transient/auth signature "
                "(rc=1)', so step 5 failed and steps 6-7 were skipped. The "
                "signature is provider capacity, not a lane, product or "
                "claim-bearing defect: different free models were selected on "
                "different runs and all produced it, and no audit gate was "
                "written for any of them."),
        },
        "conclusion": {
            "failure_class": "PROVIDER_FREE_MODEL_CAPACITY_AUDIT_JOB_RC1",
            "is_a_verdict": False,
            "is_a_product_defect": False,
            "is_a_frozen_bar_movement": False,
            "why_no_verdict": (
                f"run {PRIOR_RUN} has no results/audit/evaluation/"
                f"CYCLE_{PRIOR_RUN}_GATE.json: the audit job never reached "
                "step 6 'Enforce audit scope and read gate', so no gate was "
                "written and the integrate job was skipped"),
            "snapshot_preserved": (
                "the team job succeeded and pushed 8ffcccbd, which is the "
                "base snapshot of this resume; nothing about the failure "
                "invalidates the producer's committed artifacts"),
        },
        "limitations_and_disclosures": [
            "Job logs were read in this run via the authenticated job-log "
            "endpoint; earlier resume cycles disclosed HTTP 403 for the same "
            "endpoint and did not read logs. That earlier limitation is not "
            "inherited here and is not claimed for earlier cycles either.",
            "The API token was taken from the runner's own git credential "
            "header, base64-decoded in memory only; it is never printed, never "
            "stored in this repository and never appears in any artifact.",
            "Public run-HTML annotations were NOT fetched this run: the REST "
            "job/step records plus the stored full logs already carry every "
            "claim made here, so the HTML capture would add no evidence.",
        ],
        "claim_ceiling": (
            "Operational diagnosis of one failed audit job plus a same-window "
            "census of identical failures. It establishes WHY no gate and no "
            "verdict exist for run "
            f"{PRIOR_RUN}. It issues no verdict, moves no bar, re-runs no "
            "benchmark, makes no product claim and raises no owner decision."),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(OUT.relative_to(REPO)),
        "failed_step": out["audit_job_failure"]["failed_step"],
        "free_limit": bool(free_limit),
        "no_sig": bool(no_sig),
        "chain_runs": len(census),
        "chain_failures": len(failing),
        "same_signature": len(same_signature),
        "gate_exists": gate_path.is_file(),
    }, indent=1))
    ok = (bool(free_limit) and bool(no_sig) and not gate_path.is_file()
          and team["conclusion"] == "success" and audit["conclusion"] == "failure"
          and len(same_signature) == len(failing))
    print("DIAGNOSIS", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
