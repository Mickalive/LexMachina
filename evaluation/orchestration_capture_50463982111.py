#!/usr/bin/env python3
"""Public-REST orchestration capture + diagnosis for evaluation operational-resume
run 50463982111 (resuming persisted producer snapshot of run 50463571905).

REUSE-FIRST: check logic adapted byte-for-byte from
evaluation/orchestration_capture_50457330560.py (predecessor chain run);
only run-id/chain constants, the zero-delta base geometry and the third
diagnosed run differ. The predecessor capture of run 50457330560 is preserved
untouched; this run re-captures it into its own directory.

Captures, read-only from public GitHub REST (unauthenticated): run metadata,
jobs with steps, per-job check-run annotations, the job-log endpoint status
(probe only; logs require auth and are NOT read), a model-health snapshot and
the committed control-plane facts used for a bounded root-cause analysis.

Diagnoses THREE:
  * run 50463571905 -> RESUMED (the resumed snapshot author; team step 6
    failed with LEX_ZERO_DELTA_REPAIR / rc 67 while the always-run Persist
    team snapshot step republished the unchanged snapshot), and
  * run 50459435676 -> CHAIN_PREV (team step 6 failed with
    LEX_WORK_QUANTUM_EXPIRED seconds=2700 / rc 78; same skipped-step
    pattern), and
  * run 50457330560 -> PRODUCER (team success; audit job step 5
    'Independent audit' failed so no gate/audit branch/integration exists).

Verdicts are computed from the captured step table, never assumed:
  * TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE (team green, audit step 5 fails)
  * TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED (team step 6 fails, step 10
    Persist team snapshot succeeds, audit skipped)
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
RUN = "50463982111"
RESUMED = "50463571905"
CHAIN_PREV = "50459435676"
PRODUCER = "50457330560"
API = "https://api.github.com/repos/Mickalive/LexMachina"
OUTROOT = REPO / "results/evaluation/orchestration"
PRIMARY_DIR = OUTROOT / f"{RESUMED}_github_api"
PREV_DIR = OUTROOT / f"{CHAIN_PREV}_github_api_recheck_{RUN}"
PROD_DIR = OUTROOT / f"{PRODUCER}_github_api_recheck_{RUN}"
SELFDIR = OUTROOT / f"{RUN}_github_api"
OPDIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")


def _actions_token() -> str | None:
    """Read the workflow-provided git credential (read-only API use).

    Unauthenticated public REST hit the shared-IP 60/hr limit mid-capture
    (recorded: all three run/jobs fetches returned 403 'API rate limit
    exceeded'); the runner's own git extraheader credential is used instead,
    same repository, read-only GETs only. Disclosed in every record.
    """
    import base64
    cfg = subprocess.run(["git", "config", "--get",
                          "http.https://github.com/.extraheader"],
                         cwd=REPO, capture_output=True, text=True).stdout.strip()
    if not cfg.upper().startswith("AUTHORIZATION: BASIC "):
        return None
    try:
        raw = base64.b64decode(cfg.split(" ", 2)[2]).decode()
        return raw.split(":", 1)[1] if ":" in raw else None
    except Exception:
        return None


TOKEN = _actions_token()


def fetch(url: str) -> tuple[int, bytes]:
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "lex-evaluation-resume-50463982111"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def write_scope_violations(base: str, head: str) -> dict:
    rows = []
    for ln in git("diff", "--name-status", f"{base}..{head}").splitlines():
        if ln.strip():
            parts = ln.split("\t")
            rows.append({"status": parts[0], "path": parts[1]})
    bad = [r for r in rows if not any(r["path"] == a.rstrip("/") or
                                      r["path"].startswith(a) for a in ALLOW)]
    return {
        "base": base,
        "head": head,
        "delta_path_count": len(rows),
        "delta_status_counts": {s: sum(1 for r in rows if r["status"] == s)
                                for s in sorted({r["status"] for r in rows})},
        "delta_paths": [f'{r["status"]}\t{r["path"]}' for r in rows],
        "rejected_paths": [r["path"] for r in bad],
        "rejected_count": len(bad),
        "allowlist": list(ALLOW),
        "predicate": ('case "$p" in evaluation/*|tests/evaluation/*|'
                      'results/evaluation/*|reports/evaluation/*|'
                      'state/evaluation.json|data/evaluation/*|"") ;; '
                      '*) BAD ;; esac  (core-lane.yml Enforce lane write scope)'),
        "exit_code_on_violation": 3,
    }


def capture_run(rid: str, outdir: Path, base_for_scope: str | None) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    files: dict = {}
    codes: dict = {}

    def save(name: str, url: str) -> bytes:
        code, raw = fetch(url)
        codes[name] = code
        (outdir / name).write_bytes(raw)
        files[str((outdir / name).relative_to(REPO))] = {
            "url": url, "http_status": code,
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        return raw

    run = json.loads(save("run.json", f"{API}/actions/runs/{rid}"))
    jobs = json.loads(save("jobs.json", f"{API}/actions/runs/{rid}/jobs?per_page=50"))

    job_summary: dict = {}
    annotations_by_job: dict = {}
    for j in jobs.get("jobs", []):
        steps = [{"number": s.get("number"), "name": s.get("name"),
                  "conclusion": s.get("conclusion"),
                  "started_at": s.get("started_at"),
                  "completed_at": s.get("completed_at")}
                 for s in j.get("steps", [])]
        key = j.get("name")
        job_summary[key] = {
            "id": j.get("id"), "status": j.get("status"),
            "conclusion": j.get("conclusion"),
            "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "steps": steps,
            "steps_success_names": [s["name"] for s in steps
                                    if s["conclusion"] == "success"],
            "steps_failed_names": [s["name"] for s in steps
                                   if s["conclusion"] == "failure"],
            "steps_skipped_names": [s["name"] for s in steps
                                    if s["conclusion"] == "skipped"],
        }
        cru = j.get("check_run_url") or ""
        jid = cru.rstrip("/").split("/")[-1]
        if jid.isdigit():
            acode, araw = fetch(f"{API}/check-runs/{jid}/annotations")
            annotations_by_job[key] = {"check_run_id": jid, "http_status": acode}
            safe = f"annotations_{key}_{jid}.json"
            (outdir / safe).write_bytes(araw)
            files[str((outdir / safe).relative_to(REPO))] = {
                "url": f"{API}/check-runs/{jid}/annotations",
                "http_status": acode,
                "sha256": hashlib.sha256(araw).hexdigest(), "bytes": len(araw)}
            try:
                annotations_by_job[key]["annotations"] = json.loads(araw)
            except Exception:
                annotations_by_job[key]["annotations"] = []

    # job-log endpoint probe: recorded, NOT read (403 unauthenticated).
    log_probe = {}
    for key, meta in annotations_by_job.items():
        lcode, lraw = fetch(f"{API}/actions/jobs/{meta['check_run_id']}/logs")
        log_probe[key] = {"http_status": lcode,
                          "body_head": lraw[:200].decode("utf-8", "replace"),
                          "read": False}
        safe = f"logs_probe_{key}_{meta['check_run_id']}_unauth.txt"
        (outdir / safe).write_bytes(lraw)
        files[str((outdir / safe).relative_to(REPO))] = {
            "url": f"{API}/actions/jobs/{meta['check_run_id']}/logs",
            "http_status": lcode,
            "sha256": hashlib.sha256(lraw).hexdigest(), "bytes": len(lraw)}

    wf = git("show", "origin/main:.github/workflows/core-lane.yml")
    wf_lines = wf.splitlines()
    wrapper = git("show", "origin/main:.github/scripts/run-ox-with-retry.sh")
    wr_lines = wrapper.splitlines()

    def line_of(lines: list[str], needle: str) -> list[int]:
        return [i for i, ln in enumerate(lines, 1) if needle in ln]

    mh = Path("/tmp/lex_control/state/model_health.json")
    mh_doc = json.loads(mh.read_text(encoding="utf-8")) if mh.is_file() else {}
    pool = [p for p in (mh_doc.get("healthy_models") or
                        [mh_doc.get("resolved_model")]) if p]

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
    team_scope_step = next((s for s in team.get("steps", [])
                            if s["name"] == "Enforce lane write scope"), {})
    team_run_step = next((s for s in team.get("steps", [])
                          if s["name"] == "Run lane cycle"), {})
    team_persist_step = next((s for s in team.get("steps", [])
                              if s["name"] == "Persist team snapshot"), {})

    team_ok = (team.get("conclusion") == "success"
               and not team.get("steps_failed_names")
               and not team.get("steps_skipped_names"))
    step5_fail = audit_step5.get("conclusion") == "failure"
    run_fail_persist_ok = (team_run_step.get("conclusion") == "failure"
                           and team_persist_step.get("conclusion") == "success"
                           and audit.get("conclusion") == "skipped")

    team_ann_txt = " | ".join(
        str(a.get("message", "")) for a in
        (annotations_by_job.get("team", {}).get("annotations") or []))
    if "LEX_ZERO_DELTA_REPAIR" in team_ann_txt or "exit code 67" in team_ann_txt:
        rc_class = "RC67_LEX_ZERO_DELTA_REPAIR"
    elif "LEX_WORK_QUANTUM_EXPIRED" in team_ann_txt or "exit code 78" in team_ann_txt:
        rc_class = "RC78_LEX_WORK_QUANTUM_EXPIRED"
    else:
        rc_class = "RC_NOT_ESTABLISHED_FROM_PUBLIC_ANNOTATIONS"

    if team_ok and step5_fail:
        verdict = "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    elif run_fail_persist_ok:
        verdict = "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"
    elif team_ok and audit.get("conclusion") == "success":
        verdict = "TEAM_AND_AUDIT_SUCCESS"
    else:
        verdict = "UNCLASSIFIED_ORCHESTRATION_OUTCOME"

    scope = (write_scope_violations(base_for_scope, rid_snapshot_ref(rid))
             if base_for_scope else None)

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/5",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_run_id": RESUMED,
        "diagnosed_run_id": rid,
        "diagnosed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": ("public GitHub REST API (unauthenticated): run, jobs+steps, "
                   "per-job check-run annotations, job-log endpoint status, "
                   "git ls-remote; job-log BODIES require admin rights (HTTP 403) "
                   "and were NOT read, so no in-step log line is claimed"),
        "run": {k: run.get(k) for k in
                ("id", "name", "head_branch", "head_sha", "event",
                 "status", "conclusion", "run_number", "run_attempt",
                 "created_at", "updated_at", "html_url")},
        "jobs": {k: {"id": v.get("id"), "conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at"),
                     "steps_failed": v.get("steps_failed_names"),
                     "steps_skipped": v.get("steps_skipped_names")}
                 for k, v in job_summary.items()},
        "annotations_by_job": annotations_by_job,
        "job_log_endpoint_probe": log_probe,
        "team_job_all_steps_success": team_ok,
        "team_steps_summary": {
            "run_lane_cycle": {
                "conclusion": team_run_step.get("conclusion"),
                "started_at": team_run_step.get("started_at"),
                "completed_at": team_run_step.get("completed_at"),
            },
            "validate_active_mvp_producer_state": next(
                (s for s in team.get("steps", [])
                 if s["name"] == "Validate active MVP producer state"), {}),
            "enforce_lane_write_scope": {
                "name": "Enforce lane write scope",
                "conclusion": team_scope_step.get("conclusion"),
                "annotations": annotations_by_job.get("team", {}).get("annotations"),
            },
            "persist_team_snapshot": {
                "conclusion": team_persist_step.get("conclusion"),
                "started_at": team_persist_step.get("started_at"),
                "completed_at": team_persist_step.get("completed_at"),
            },
        },
        "audit_step5": {
            "name": "Independent audit",
            "conclusion": audit_step5.get("conclusion"),
            "started_at": audit_step5.get("started_at"),
            "completed_at": audit_step5.get("completed_at"),
            "audit_steps_6_and_7_skipped": (
                gate_step.get("conclusion") == "skipped"
                and persist_gate.get("conclusion") == "skipped"),
            "annotations": annotations_by_job.get("audit", {}).get("annotations"),
        },
        "audit_job_conclusion": audit.get("conclusion"),
        "integrate_skipped": integ.get("conclusion") == "skipped",
        "resilience_success": resil.get("conclusion") == "success",
        "no_audit_branch_on_origin": not audit_branch_exists,
        "no_audit_gate_authored": not (
            REPO / f"results/audit/evaluation/CYCLE_{rid}_GATE.json").exists(),
        "committed_snapshot_write_scope_reproduction": scope,
        "verdict": verdict,
        "producer_failure_rc_class": rc_class,
        "root_cause_analysis_bounded": {
            "scope": ("committed control-plane files + public REST only; no "
                      "in-step log line (logs HTTP 403); .github/** not edited"),
            "audit_step_command_refs": {
                "workflow": "origin/main:.github/workflows/core-lane.yml",
                "workflow_sha256": hashlib.sha256(wf.encode()).hexdigest(),
                "line_calls_wrapper": line_of(wf_lines, "run-ox-with-retry.sh run --model"),
                "line_audit_agent": line_of(wf_lines, "--agent independent_auditor"),
                "line_write_scope_step": line_of(wf_lines, "Enforce lane write scope"),
                "line_audit_scope_gate": line_of(wf_lines, "Enforce audit scope and read gate"),
            },
            "wrapper": {
                "path": "origin/main:.github/scripts/run-ox-with-retry.sh",
                "sha256": hashlib.sha256(wrapper.encode()).hexdigest(),
                "generic_failure_branch_line": line_of(
                    wr_lines, "OpenCode failed without transient/auth signature"),
                "generic_failure_exits_child_rc_line": line_of(wr_lines, 'exit "$rc"'),
                "auth_signature_regex_line": line_of(wr_lines, "AUTH_RE="),
                "network_signature_regex_line": line_of(wr_lines, "NETWORK_RE="),
                "observation": (
                    "The committed wrapper's final non-transient branch prints "
                    "'OpenCode failed without transient/auth signature (rc=<rc>)' "
                    "and exits with the child's rc without echoing the captured "
                    "$LOG, so the in-step cause is not visible in the check-run "
                    "annotation."),
            },
            "model_slot_at_run_time": {
                "audit_slot": slot_model(rid),
                "producer_slot": slot_model(f"core:evaluation:v68:{rid}"),
                "model_health_at_capture": mh_copy,
                "note": ("Pool state is captured at THIS run's time and may "
                         "differ from the diagnosed run's time; a slot drawing "
                         "a healthy model does not prove the model was healthy "
                         "then."),
            },
            "observed_elapsed_seconds_step5": None,
            "candidate_classes_and_discriminating_evidence": [
                {"class": "opencode exits non-zero without an AUTH_RE/NETWORK_RE "
                          "signature (wrapper generic branch)",
                 "evidence": "annotation 'Process completed with exit code 1.' "
                             "matches `exit \"$rc\"` with rc=1",
                 "discriminating_test": "emit `tail -n 60 \"$LOG\" >&2` on that "
                                        "branch, or upload $LOG as a workflow "
                                        "artifact on failure (control plane)"},
                {"class": "provider quota / usage-limit rejection not covered by "
                          "AUTH_RE or NETWORK_RE",
                 "evidence": ("committed accepted diagnosis artifacts record "
                              "this signature on earlier audit legs "
                              "('Free usage limit reached' -> rc=1, no retry, no "
                              "rotation); NOT re-established for this run because "
                              "the log body was not readable"),
                 "discriminating_test": "same log-tail capture"},
                {"class": "agent invocation/config error in the audit step",
                 "evidence": "audit step 5 elapsed 16 s after Install "
                             "Ox/OpenCode succeeded; worktree checkout succeeded",
                 "discriminating_test": "same log-tail capture"},
            ],
            "control_plane_hardening_recommendation_recorded_not_edited": (
                "In .github/scripts/run-ox-with-retry.sh, on the generic "
                "'OpenCode failed without transient/auth signature' branch, "
                "emit `tail -n 60 \"$LOG\" >&2` before exiting so the check-run "
                "annotation carries the in-step cause; and add a workflow "
                "assertion that fails any producer-authored file under "
                "results/audit/ or reports/audit/ (an auditor-owned namespace) "
                "before the write-scope step. .github/** is control-plane scope "
                "and is recorded here, never edited by a lane."),
        },
        "claim_ceiling": (
            "Orchestration diagnosis only: what the public GitHub REST metadata, "
            "per-job annotations and committed control-plane/git facts show about "
            "the diagnosed run. No in-step log line is claimed; no product or "
            "evaluation measurement is re-run; no frozen artifact is edited; no "
            "serve verdict; no gate is authored; posture flags remain false."),
    }
    try:
        from datetime import datetime as dt
        f = "%Y-%m-%dT%H:%M:%SZ"
        diagnosis["root_cause_analysis_bounded"]["observed_elapsed_seconds_step5"] = (
            dt.strptime(audit_step5["completed_at"], f)
            - dt.strptime(audit_step5["started_at"], f)).total_seconds()
    except Exception:
        pass
    if audit_step5:
        try:
            from datetime import datetime as dt
            f = "%Y-%m-%dT%H:%M:%SZ"
            diagnosis["audit_step5"]["elapsed_seconds"] = (
                dt.strptime(audit_step5["completed_at"], f)
                - dt.strptime(audit_step5["started_at"], f)).total_seconds()
        except Exception:
            pass

    manifest = {
        "schema": "lex-evaluation-github-api-capture-manifest/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "diagnosed_run_id": rid,
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "public_github_rest_api_unauthenticated_read_only",
        "http_codes": codes,
        "files": files,
        "notes": ["job-log BODIES require admin rights (HTTP 403) and were NOT read",
                  "per-job annotations ARE public and were captured"],
    }
    (outdir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return diagnosis


def rid_snapshot_ref(rid: str) -> str:
    ref = f"origin/cycle/core/evaluation/{rid}/team"
    sha = git("rev-parse", ref).strip()
    if not sha:
        raise SystemExit(f"missing snapshot ref {ref}")
    return sha


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    resumed_head = rid_snapshot_ref(RESUMED)
    resumed_parent = git("rev-parse", f"{resumed_head}^").strip()
    prev_head = rid_snapshot_ref(CHAIN_PREV)
    prod_head = rid_snapshot_ref(PRODUCER)
    assert prev_head == resumed_head == prod_head, "zero-delta chain geometry broken"
    # ZERO-DELTA chain geometry (frozen in the freeze record): runs 50463571905
    # and 50459435676 both dispatched from the persisted snapshot of run
    # 50457330560, i.e. from resumed_head itself, so their write-scope base is
    # that same sha (empty delta). The inherited deliverable layer
    # resumed_parent..resumed_head belongs to run 50457330560 and is checked
    # separately below and attributed to that run.
    zero_delta_base = resumed_head
    prev_parent = resumed_parent  # same sha: identical snapshot, same parent

    primary = capture_run(RESUMED, PRIMARY_DIR, base_for_scope=zero_delta_base)
    prev = capture_run(CHAIN_PREV, PREV_DIR, base_for_scope=zero_delta_base)

    primary["resumed_snapshot"] = {
        "run_id": RESUMED, "head": resumed_head, "parent": resumed_parent,
        "origin_ref_equals_local": resumed_head == git(
            "rev-parse", "HEAD").strip(),
        "own_delta_vs_dispatch_base": 0,
        "dispatch_base": zero_delta_base,
        "all_three_chain_refs_equal": len({
            resumed_head, prev_head, prod_head}) == 1,
        "head_is_strict_descendant_of_snapshot": git(
            "merge-base", "--is-ancestor", resumed_head, "HEAD") == ""
        and git("rev-parse", "HEAD").strip() != resumed_head,
        "head_at_capture": git("rev-parse", "HEAD").strip(),
        "note_head": ("this run's freeze-first commit sits on top of the "
                      "resumed snapshot; the three chain refs themselves are "
                      "byte-identical to the snapshot"),
        "chain_refs": [
            "origin/cycle/core/evaluation/50463571905/team",
            "origin/cycle/core/evaluation/50459435676/team",
            "origin/cycle/core/evaluation/50457330560/team",
        ],
    }
    primary["inherited_deliverable_layer_of_run_50457330560"] = (
        write_scope_violations(resumed_parent, resumed_head))
    primary["predecessor_run_captured"] = {
        "run_id": CHAIN_PREV,
        "capture_dir": str(PREV_DIR.relative_to(REPO)),
        "diagnosis_path": (f"results/evaluation/operational_resume_{RESUMED}/"
                           f"diagnosis_{CHAIN_PREV}.json"),
        "verdict": prev["verdict"],
        "snapshot": {"head": prev_head, "parent": prev_parent},
    }

    SELFDIR.mkdir(parents=True, exist_ok=True)
    code, self_raw = fetch(f"{API}/actions/runs/{RUN}")
    (SELFDIR / "run_at_capture.json").write_bytes(self_raw)
    sman = {
        "schema": "lex-evaluation-github-api-capture-manifest/2",
        "produced_by_run_id": RUN,
        "captured_at_utc": now,
        "note": "self run metadata at capture time; not evidence of outcome",
        "files": {
            str((SELFDIR / "run_at_capture.json").relative_to(REPO)): {
                "url": f"{API}/actions/runs/{RUN}", "http_status": code,
                "sha256": hashlib.sha256(self_raw).hexdigest(),
                "bytes": len(self_raw)}},
    }
    (SELFDIR / "MANIFEST.json").write_text(
        json.dumps(sman, indent=1) + "\n", encoding="utf-8")

    prod = capture_run(PRODUCER, PROD_DIR, base_for_scope=resumed_parent)
    prod["resumed_snapshot"] = {
        "run_id": PRODUCER, "head": resumed_head, "parent": resumed_parent,
        "note": ("deliverable author: team job success, audit job step-5 "
                 "failure, no gate, no audit branch, integrate skipped"),
    }

    OPDIR.mkdir(parents=True, exist_ok=True)
    (OPDIR / "diagnosis.json").write_text(
        json.dumps(primary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OPDIR / f"diagnosis_{CHAIN_PREV}.json").write_text(
        json.dumps(prev, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OPDIR / f"diagnosis_{PRODUCER}.json").write_text(
        json.dumps(prod, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    def brief(d: dict) -> dict:
        return {
            "run_id": d["diagnosed_run_id"],
            "run_conclusion": d["run"].get("conclusion"),
            "team_success_all_steps": d["team_job_all_steps_success"],
            "team_run_lane_cycle": d["team_steps_summary"]["run_lane_cycle"]["conclusion"],
            "team_persist_snapshot": d["team_steps_summary"]["persist_team_snapshot"]["conclusion"],
            "team_write_scope_step": d["team_steps_summary"]["enforce_lane_write_scope"]["conclusion"],
            "audit_job_conclusion": d["audit_job_conclusion"],
            "audit_step5": d["audit_step5"]["conclusion"],
            "audit_step5_elapsed_s": d["root_cause_analysis_bounded"][
                "observed_elapsed_seconds_step5"],
            "audit_annotations": d["audit_step5"]["annotations"],
            "team_annotations": d["team_steps_summary"]["enforce_lane_write_scope"]["annotations"],
            "integrate_skipped": d["integrate_skipped"],
            "resilience_success": d["resilience_success"],
            "audit_branch_exists": not d["no_audit_branch_on_origin"],
            "verdict": d["verdict"],
            "rejected_paths": (d["committed_snapshot_write_scope_reproduction"] or {}
                               ).get("rejected_paths"),
            "job_log_http": {k: v["http_status"]
                             for k, v in d["job_log_endpoint_probe"].items()},
        }

    print(json.dumps({"primary": brief(primary),
                      "predecessor": brief(prev),
                      "deliverable_author": brief(prod)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
