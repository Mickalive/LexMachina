#!/usr/bin/env python3
"""Public-REST orchestration capture + diagnosis for evaluation operational-resume
run 50448456158 (resuming the persisted snapshot of run 50446207151).

Captures, read-only from public GitHub REST (unauthenticated): run metadata,
jobs with steps, check-run annotations, fresh model-health snapshot, and the
public commit API for product commit 51d306c. Job logs require auth (HTTP 403)
and are NOT read; no in-step log line is claimed.

Diagnoses BOTH:
  * run 50446207151 (the resumed snapshot author), and
  * run 50445431646 (its predecessor snapshot author).

Also records the committed control-plane facts used for the bounded root-cause
analysis of the audit step-5 failure.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
CHAIN_PREV = "50445431646"
API = "https://api.github.com/repos/Mickalive/LexMachina"
OUTROOT = REPO / "results/evaluation/orchestration"
PRIMARY_DIR = OUTROOT / f"{RESUMED}_github_api_recheck"
# non-colliding run-scoped dir: run 50446207151 already captured the
# 50445431646 predecessor into 50445431646_github_api_recheck (preserved)
PREV_DIR = OUTROOT / f"{CHAIN_PREV}_github_api_recheck_{RUN}"
SELFDIR = OUTROOT / f"{RUN}_github_api"
OPDIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"


def fetch(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-resume"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def capture_run(rid: str, outdir: Path, save_commit: bool = False) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    files = {}
    codes = {}

    def save(name: str, url: str) -> bytes:
        code, raw = fetch(url)
        codes[name] = code
        (outdir / name).write_bytes(raw)
        files[str((outdir / name).relative_to(REPO))] = {
            "url": url, "http_status": code,
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        return raw

    run = json.loads(save("run.json", f"{API}/actions/runs/{rid}"))
    jobs = json.loads(save("jobs.json", f"{API}/actions/runs/{rid}/jobs"))

    job_summary = {}
    audit_check_run_id = None
    for j in jobs.get("jobs", []):
        steps = [{"number": s.get("number"), "name": s.get("name"),
                  "conclusion": s.get("conclusion"),
                  "started_at": s.get("started_at"),
                  "completed_at": s.get("completed_at")}
                 for s in j.get("steps", [])]
        key = j.get("name")
        job_summary[key] = {
            "id": j.get("id"), "conclusion": j.get("conclusion"),
            "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "steps": steps,
            "steps_success_names": [s["name"] for s in steps if s["conclusion"] == "success"],
            "steps_failed_names": [s["name"] for s in steps if s["conclusion"] == "failure"],
            "steps_skipped_names": [s["name"] for s in steps if s["conclusion"] == "skipped"],
        }
        if key == "audit":
            cru = j.get("check_run_url") or ""
            if cru.rstrip("/").split("/")[-1].isdigit():
                audit_check_run_id = cru.rstrip("/").split("/")[-1]

    ann_url = (f"{API}/check-runs/{audit_check_run_id}/annotations"
               if audit_check_run_id else f"{API}/actions/runs/{rid}/annotations")
    code, ann_raw = fetch(ann_url)
    codes["annotations.json"] = code
    (outdir / "annotations.json").write_bytes(ann_raw)
    files[str((outdir / "annotations.json").relative_to(REPO))] = {
        "url": ann_url, "http_status": code,
        "sha256": hashlib.sha256(ann_raw).hexdigest(), "bytes": len(ann_raw)}
    try:
        ann = json.loads(ann_raw)
    except Exception:
        ann = []

    if save_commit:
        save("commit_51d306c.json", f"{API}/commits/51d306c")

    # committed control-plane facts
    wf = git("show", "origin/main:.github/workflows/core-lane.yml")
    wf_lines = wf.splitlines()
    wrapper = git("show", "origin/main:.github/scripts/run-ox-with-retry.sh")
    wr_lines = wrapper.splitlines()

    def line_of(text_lines: list[str], needle: str) -> list[int]:
        return [i for i, ln in enumerate(text_lines, 1) if needle in ln]

    mh = Path("/tmp/lex_control/state/model_health.json")
    mh_doc = json.loads(mh.read_text(encoding="utf-8")) if mh.is_file() else {}
    pool = mh_doc.get("healthy_models") or [mh_doc.get("resolved_model")]
    pool = [p for p in pool if p]

    def slot_model(key: str) -> dict:
        h = hashlib.sha256(key.encode()).hexdigest()[:8]
        idx = int(h, 16) % len(pool) if pool else None
        return {"slot_key": key, "sha256_prefix8": h, "model_index": idx,
                "selected_model": pool[idx] if idx is not None else None,
                "pool": pool}

    mh_copy = {
        "source": "/tmp/lex_control/state/model_health.json",
        "sha256": hashlib.sha256(mh.read_bytes()).hexdigest() if mh.is_file() else None,
        "last_checked_at": mh_doc.get("last_checked_at"),
        "last_checked_run_id": mh_doc.get("last_checked_run_id"),
        "healthy": mh_doc.get("healthy"),
        "healthy_models": pool,
    }
    mh_out = outdir / "model_health_at_freeze.json"
    mh_out.write_text(json.dumps(mh_copy, indent=1) + "\n", encoding="utf-8")
    files[str(mh_out.relative_to(REPO))] = {
        "url": "local:/tmp/lex_control/state/model_health.json",
        "http_status": None,
        "sha256": hashlib.sha256(mh_out.read_bytes()).hexdigest(),
        "bytes": mh_out.stat().st_size}

    lsr = subprocess.run(["git", "ls-remote", "origin",
                          f"refs/heads/cycle/core/evaluation/{rid}/*"],
                         cwd=REPO, capture_output=True, text=True)
    audit_branch_exists = any("/audit" in ln for ln in lsr.stdout.splitlines())

    team = job_summary.get("team", {})
    audit = job_summary.get("audit", {})
    integ = job_summary.get("integrate", {})
    resil = job_summary.get("resilience", {})
    audit_step5 = next((s for s in audit.get("steps", [])
                        if s["name"] == "Independent audit"), {})
    gate_step = next((s for s in audit.get("steps", [])
                      if s["name"] == "Enforce audit scope and read gate"), {})
    persist_gate = next((s for s in audit.get("steps", [])
                         if s["name"] == "Persist audit snapshot"), {})
    ann_texts = [a.get("message") for a in ann] if isinstance(ann, list) else []
    ann_paths = [a.get("path") for a in ann] if isinstance(ann, list) else []

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/4",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_run_id": RESUMED,
        "diagnosed_run_id": rid,
        "diagnosed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": ("public GitHub REST API (unauthenticated): run, jobs+steps, "
                   "check-run annotations + git ls-remote; job logs are HTTP 403 "
                   "unauthenticated and were NOT read"),
        "run": {k: run.get(k) for k in
                ("id", "name", "head_branch", "head_sha", "username", "event",
                 "status", "conclusion", "run_number", "run_attempt",
                 "created_at", "updated_at", "html_url")},
        "jobs": {k: {"id": v.get("id"), "conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at"),
                     "steps_failed": v.get("steps_failed_names"),
                     "steps_skipped": v.get("steps_skipped_names")}
                 for k, v in job_summary.items()},
        "team_job_all_steps_success": (
            team.get("conclusion") == "success"
            and not team.get("steps_failed_names")
            and not team.get("steps_skipped_names")),
        "audit_step5": {
            "name": "Independent audit",
            "conclusion": audit_step5.get("conclusion"),
            "started_at": audit_step5.get("started_at"),
            "completed_at": audit_step5.get("completed_at"),
            "audit_steps_6_and_7_skipped": (
                gate_step.get("conclusion") == "skipped"
                and persist_gate.get("conclusion") == "skipped"),
            "annotations": [{"path": p, "message": m}
                            for p, m in zip(ann_paths, ann_texts)],
        },
        "integrate_skipped": integ.get("conclusion") == "skipped",
        "resilience_success": resil.get("conclusion") == "success",
        "no_audit_branch_on_origin": not audit_branch_exists,
        "no_audit_gate_authored": not (
            REPO / f"results/audit/evaluation/CYCLE_{rid}_GATE.json").exists(),
        "verdict": "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
        "root_cause_analysis_bounded": {
            "scope": ("committed control-plane files only; no in-step log line "
                      "(logs HTTP 403); no .github edit"),
            "audit_step_command_refs": {
                "workflow": "origin/main:.github/workflows/core-lane.yml",
                "workflow_sha256": hashlib.sha256(wf.encode()).hexdigest(),
                "line_calls_wrapper": line_of(wf_lines, "run-ox-with-retry.sh run --model"),
                "line_audit_agent": line_of(wf_lines, "--agent independent_auditor"),
                "audit_step5_starts_at_wrapper": (
                    "bash .github/scripts/run-ox-with-retry.sh run --model "
                    "$LEX_MODEL --agent independent_auditor ..."),
            },
            "wrapper": {
                "path": "origin/main:.github/scripts/run-ox-with-retry.sh",
                "sha256": hashlib.sha256(wrapper.encode()).hexdigest(),
                "generic_failure_branch_line": line_of(
                    wr_lines, "OpenCode failed without transient/auth signature"),
                "generic_failure_exits_child_rc_line": line_of(
                    wr_lines, 'exit "$rc"'),
                "auth_signature_regex_line": line_of(wr_lines, "AUTH_RE="),
                "network_signature_regex_line": line_of(wr_lines, "NETWORK_RE="),
                "zero_delta_guard_line": line_of(wr_lines, "LEX_ZERO_DELTA_REPAIR"),
                "observation": (
                    "The committed wrapper's final non-transient branch prints "
                    "'OpenCode failed without transient/auth signature (rc=<rc>)' "
                    "and exits with the child's rc. The audit job annotation is "
                    "'Process completed with exit code 1.', consistent with that "
                    "branch with rc=1 (opencode exited 1), OR with the rc=0 / "
                    "restore-overlay path. The wrapper does NOT echo the captured "
                    "$LOG on that branch, so the in-step cause is not visible in "
                    "the annotation."),
            },
            "model_slot_at_run_time": {
                "audit_step_sets_LEX_MODEL_SLOT": any(
                    "LEX_MODEL_SLOT" in ln for ln in wf_lines[
                        next((i for i, l in enumerate(wf_lines)
                              if "Independent audit" in l), 0):
                        next((i for i, l in enumerate(wf_lines)
                              if "Enforce audit scope and read gate" in l),
                             len(wf_lines))]),
                "audit_slot": slot_model(rid),
                "producer_slot": slot_model(f"core:evaluation:v68:{rid}"),
                "model_health_at_capture": mh_copy,
                "note": ("The audit slot and the producer slot hash to members of "
                         "the healthy free pool under the committed wrapper "
                         "(see audit_slot and producer_slot above); the producer "
                         "job ran its slot to success in the same run, so "
                         "model-wide death is not supported as the sole cause. "
                         "Health pool state is captured at THIS run's time and "
                         "may differ from run time."),
            },
            "observed_elapsed_seconds_step5": None,
            "candidate_classes_and_discriminating_evidence": [
                {"class": "opencode exits non-zero without an AUTH_RE/NETWORK_RE "
                          "signature (generic branch)",
                 "evidence": "annotation 'Process completed with exit code 1.' "
                             "matches exit \"$rc\" with rc=1",
                 "discriminating_test": "echo tail of $LOG on the generic failure "
                                        "branch (control-plane change) or upload "
                                        "$LOG as an artifact on failure"},
                {"class": "agent invocation/config error in the audit step",
                 "evidence": "audit step 5 elapsed ~16s after Install "
                             "Ox/OpenCode succeeded; worktree checkout succeeded",
                 "discriminating_test": "same log-tail capture; a trivial "
                                        "independent_auditor probe run"},
                {"class": "model/provider error not matching the committed regexes",
                 "evidence": "wrapper matched neither AUTH_RE nor NETWORK_RE "
                             "(otherwise it would rotate/retry and not exit 1 "
                             "on attempt 1)",
                 "discriminating_test": "same log-tail capture"},
            ],
            "control_plane_hardening_recommendation_recorded_not_edited": (
                "In .github/scripts/run-ox-with-retry.sh, on the generic "
                "'OpenCode failed without transient/auth signature' branch, "
                "emit `tail -n 60 \"$LOG\" >&2` before exiting so the check-run "
                "annotation carries the in-step cause; optionally upload $LOG as "
                "a workflow artifact on every failure. .github/** is "
                "control-plane scope and is recorded here, never edited by a lane."),
        },
        "claim_ceiling": (
            "Orchestration diagnosis only: what the public GitHub REST metadata "
            "and committed control-plane files show about the diagnosed run. No "
            "in-step log line is claimed; no product/evaluation measurement is "
            "re-run; no frozen artifact is edited; no serve verdict; no gate is "
            "authored; posture flags remain false."),
    }
    try:
        from datetime import datetime as dt
        f = "%Y-%m-%dT%H:%M:%SZ"
        diagnosis["root_cause_analysis_bounded"]["observed_elapsed_seconds_step5"] = (
            dt.strptime(audit_step5["completed_at"], f)
            - dt.strptime(audit_step5["started_at"], f)).total_seconds()
    except Exception:
        pass

    manifest = {
        "schema": "lex-evaluation-github-api-capture-manifest/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "diagnosed_run_id": rid,
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "public_github_rest_api_unauthenticated_read_only",
        "http_codes": codes,
        "files": files,
        "notes": [
            "job logs endpoint requires authentication (HTTP 403) and was NOT read",
        ],
    }
    (outdir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return diagnosis


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    primary = capture_run(RESUMED, PRIMARY_DIR, save_commit=True)
    prev = capture_run(CHAIN_PREV, PREV_DIR)
    primary["predecessor_run_captured"] = {
        "run_id": CHAIN_PREV,
        "capture_dir": str(PREV_DIR.relative_to(REPO)),
        "diagnosis_path": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{CHAIN_PREV}.json",
        "verdict": prev["verdict"],
        "same_pattern": (
            prev["team_job_all_steps_success"]
            and prev["audit_step5"]["conclusion"] == "failure"
            and prev["integrate_skipped"]
            and prev["resilience_success"]),
    }

    # self run metadata at capture time (in-progress; not evidence of outcome)
    SELFDIR.mkdir(parents=True, exist_ok=True)
    code, self_raw = fetch(f"{API}/actions/runs/{RUN}")
    (SELFDIR / "run_at_capture.json").write_bytes(self_raw)
    sman = {
        "schema": "lex-evaluation-github-api-capture-manifest/1",
        "produced_by_run_id": RUN,
        "captured_at_utc": now,
        "note": "self run metadata at capture time (in_progress); not evidence",
        "files": {
            str((SELFDIR / "run_at_capture.json").relative_to(REPO)): {
                "url": f"{API}/actions/runs/{RUN}", "http_status": code,
                "sha256": hashlib.sha256(self_raw).hexdigest(),
                "bytes": len(self_raw)}},
    }
    (SELFDIR / "MANIFEST.json").write_text(
        json.dumps(sman, indent=1) + "\n", encoding="utf-8")

    OPDIR.mkdir(parents=True, exist_ok=True)
    (OPDIR / "diagnosis.json").write_text(
        json.dumps(primary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OPDIR / f"diagnosis_{CHAIN_PREV}.json").write_text(
        json.dumps(prev, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "primary": {
            "run_id": RESUMED,
            "run_conclusion": primary["run"]["conclusion"],
            "team_success_all_steps": primary["team_job_all_steps_success"],
            "audit_step5": primary["audit_step5"]["conclusion"],
            "annotations": primary["audit_step5"]["annotations"],
            "integrate_skipped": primary["integrate_skipped"],
            "resilience_success": primary["resilience_success"],
            "elapsed_s_step5": primary["root_cause_analysis_bounded"]["observed_elapsed_seconds_step5"],
            "audit_branch_exists": not primary["no_audit_branch_on_origin"],
        },
        "predecessor": {
            "run_id": CHAIN_PREV,
            "run_conclusion": prev["run"]["conclusion"],
            "team_success_all_steps": prev["team_job_all_steps_success"],
            "audit_step5": prev["audit_step5"]["conclusion"],
            "annotations": prev["audit_step5"]["annotations"],
            "integrate_skipped": prev["integrate_skipped"],
            "resilience_success": prev["resilience_success"],
            "elapsed_s_step5": prev["root_cause_analysis_bounded"]["observed_elapsed_seconds_step5"],
            "audit_branch_exists": not prev["no_audit_branch_on_origin"],
        },
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
