#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50244904988.

Resumes the persisted producer snapshot of run 50244280745 (team ref
1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96) WITHOUT restarting or overwriting it.

Hypotheses frozen in evaluation/OPERATIONAL_RESUME_50244904988_HYPOTHESIS_V1.json:
  H1  Run 50244280745 failed in its TEAM job 154964080138 (not an audit leg):
      only step 'Run lane cycle' failed after ~167 s with '##[error]
      LEX_ZERO_DELTA_REPAIR' and exit code 67 because the evaluation lane
      exports LEX_REQUIRE_DELTA=1 and the agent returned rc 0 with an empty
      repository delta ('nothing to commit, working tree clean').  Validate
      active MVP producer state and Enforce lane write scope were skipped;
      Persist team snapshot succeeded and pushed the unchanged snapshot
      1ee9eb12; audit and integrate were skipped; resilience succeeded and
      dispatched this resume; no audit ref and no gate file exist for
      50244280745.  Quoted 'LEX_WORK_QUANTUM_EXPIRED'/'exit code 78' text in
      this log is nested predecessor text, not this job's exit.
  H2  The persisted snapshot 1ee9eb12 verifies from committed bytes: HEAD and
      resumed team ref point to it; state twins byte-identical at frozen
      0e71d2ea...; evidence_refs_n == len(evidence_refs) with zero duplicates
      and all refs resolving; posture flags all false; accepted_run_id
      40258497460; continue_recommended false; frozen rubric/instrument/gate/
      correction-note/product-mount/predecessor-pack pins all match.
  H3  v68 ordered item (2) stays NOT_YET_DISCRIMINATING: the pinned predecessor
      gate result (sha256 0866f456...) reports P1=true, P2=false (server/served
      deficit 1: frozen 4 vs post-repair 3), P3=false (0 scored counter
      candidates on packet-of-record 39319405429); the product mount is
      unchanged at fe3e1030.  Conditional re-measure NOT executed; no
      falsifier/D2 probe/174k benchmark/synthetic stand-in; no frozen edit;
      no serve verdict.
  H4  Predecessor work and v68 item-(1) are preserved: predecessor report/
      verification/summary pins hold, correction note sha256 b10eeb3a intact,
      predecessor reuse record pinned (43/1/4 multilingual/provenance; the
      repaired contract suite 12/12), and the committed predecessor contract
      suite re-executed unchanged under the committed no-pytest shim passes
      12/12 (preserved under this run id).

Modes:
  --phase pre    -> verification on freeze-time state (default)
  --phase post   -> re-verification after the sanctioned state update

No benchmark/falsifier/probe/174k run.  The only outbound touch is a read-only
`git ls-remote --heads origin` for ref confirmation.  No frozen edit.  Writes
only results/evaluation/operational_resume_50244280745/verification_*.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50244904988"
RESUMED = "50244280745"
PREDECESSOR = "50239776208"
SNAPSHOT_HEAD = "1ee9eb12d3be6039839fd593ce6d3cbbfdf8de96"
STATE_PIN = "0e71d2eadef353df9b89731b76e2387455823e8ab1db589eaf6cef37a2b693d7"
BASELINE_REFS = 1013
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"

HYP_REL = f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_HYPOTHESIS_V1.json"
FREEZE_REL = f"evaluation/OPERATIONAL_RESUME_{RUN_ID}_FREEZE_V1.json"
CAPTURE_DIR = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
ACCEPTED_GATE_SHA = "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
RULES_GEOMETRY_SHA = "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
INSTRUMENT_SHA = "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"

PRED_DIR_REL = "results/evaluation/operational_resume_50233797072"
PRED_SUMMARY = f"{PRED_DIR_REL}/summary_50239776208.json"
PRED_PRE = f"{PRED_DIR_REL}/verification_50239776208.json"
PRED_POST = f"{PRED_DIR_REL}/verification_50239776208_post_update.json"
PRED_REPORT = "reports/evaluation/OPERATIONAL_RESUME_50239776208_AUDIT_READY.md"
PRED_SUMMARY_SHA = "bbb7ccdc94aaee771f056320bf3feb4da0fbcd14e9e6cd333c7fc1292a9d4d11"
PRED_PRE_SHA = "f4d22c802bc08f33cbe997b05ffe6eb5bd74849a737023d328196fe92705f023"
PRED_POST_SHA = "ccdc1a8c988e2979bd570f10daf11caf08ecf5a43045241b8570caf2d87a8d81"
PRED_REPORT_SHA = "d98def77de7fed3ade0c875fcc1ee77daecfcc3a5527048d04e8739da96b723b"
PRED_VERDICT = "SNAPSHOT_50233797072_VERIFIED_AUDIT_READY"
PRED_REUSE = "results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json"
PRED_REUSE_SHA = "65d5698f533eac827bd2c41843ac716f66ec2c2ff0a945d059f9154590359ec3"
PRED_RECHECK = f"results/evaluation/orchestration/{RUN_ID}_recheck_predecessor_contract.json"

ITEM2_OUT = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
ITEM2_SHA = "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2"
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
PRODUCT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
PRODUCT_STATE_SHA = "31100e105eb0d389ca358c5c3f9809fb164811c39b334885ed1416066f9a70ab"
PRODUCT_LEG_SHA = "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce"

TEAM_JOB = 154964080138
TEAM_LOG_SHA = "8e75e3070944ff6db079ae99ff74ab29dc97890663734a795e96280917251758"
TEAM_LOG_BYTES = 272322
TEAM_LOG_LINES = 2784
PRED_AUDIT_LOG_SHA = "998b26fa1058183ee99343772b9b810b8c2676cb130ea252b16d22084ed37937"
STATE_UPDATE_RECORD = f"results/evaluation/operational_resume_{RESUMED}/state_update_{RUN_ID}.json"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha256_rel(rel: str) -> str | None:
    p = REPO / rel
    return sha256_file(p) if p.is_file() else None


def load(rel: str | Path):
    p = Path(rel)
    if not p.is_absolute():
        p = REPO / p
    return json.loads(p.read_text(encoding="utf-8"))


def exists(rel: str) -> bool:
    return (REPO / rel).exists()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*args: str, cwd: Path = REPO) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       timeout=60, check=False)
    return (r.stdout or "") + (r.stderr or "")


def write(name: str, obj: dict) -> str:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    path = RUN_DIR / name
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")
    return str(path.relative_to(REPO))


# --------------------------------------------------------------------------- #
def h1_orchestration() -> tuple[dict, bool]:
    raw_run = load(CAPTURE_DIR / f"run_{RESUMED}.json")
    run = raw_run.get("workflow_run", raw_run)
    jobs = load(CAPTURE_DIR / f"jobs_{RESUMED}.json").get("jobs", [])
    by = {j["name"]: j for j in jobs}
    team = by.get("team", {})
    audit = by.get("audit", {})
    integ = by.get("integrate", {})
    resil = by.get("resilience", {})

    def steps(job):
        return {s["name"]: s.get("conclusion") for s in job.get("steps", [])}

    tsteps = steps(team)
    failed_team = [n for n, c in tsteps.items() if c == "failure"]

    extract_rel = (f"results/evaluation/orchestration/{RUN_ID}_github_api/"
                   f"team_job_{TEAM_JOB}_run{RESUMED}_signature_extract.json")
    ext = load(REPO / extract_rel)
    log_meta = ext.get("log") or {}
    sig = ext.get("signature_lines") or {}

    def last_line(section: str, needle: str | None = None):
        items = sig.get(section) or []
        if needle is not None:
            items = [x for x in items if needle in (x.get("text") or "")]
        if not items:
            return None
        return {"line_no": items[-1].get("line_no"), "text": items[-1].get("text")}

    zero = last_line("zero_delta_error", "##[error]LEX_ZERO_DELTA_REPAIR")
    exit67 = last_line("exit_67", "exit code 67")
    clean = last_line("working_tree_clean")
    branch = last_line("branch_switched")
    require_delta = (sig.get("repo_require_delta_export") or [])
    resume_env = (sig.get("resume_from_env") or [])
    quoted_wq = sig.get("quoted_work_quantum_warning") or []
    quoted_78 = sig.get("quoted_exit_78") or []
    step_outcomes = ext.get("step_outcome_lines") or []
    last_two_outcomes = [x.get("text", "") for x in step_outcomes[-2:]]

    ann = load(CAPTURE_DIR / f"annotations_team_job_{TEAM_JOB}.json") or []
    ann_failure_msgs = [a.get("message") for a in ann
                        if a.get("annotation_level") == "failure"]
    ann_warning_msgs = [a.get("message") for a in ann
                        if a.get("annotation_level") == "warning"]

    manifest = load(CAPTURE_DIR / "MANIFEST.json")
    lsremote = git("ls-remote", "--heads", "origin")
    refs_for_resumed = [ln for ln in lsremote.splitlines()
                        if f"/{RESUMED}/" in ln]
    team_ref_line = [ln for ln in refs_for_resumed
                     if ln.rstrip().endswith(f"/cycle/core/evaluation/{RESUMED}/team")]
    audit_ref_present = any(f"/{RESUMED}/audit" in ln for ln in lsremote.splitlines())
    team_ref_head = team_ref_line[0].split()[0] if team_ref_line else None

    pred_extract = load(
        CAPTURE_DIR / f"predecessor_audit_job_154963573105_signature_extract.json")
    pred_sig = pred_extract.get("signature_lines") or {}
    pred_audit_jobs = load(CAPTURE_DIR / f"jobs_{PREDECESSOR}.json").get("jobs", [])
    pred_audit_job = {j["name"]: j for j in pred_audit_jobs}.get("audit", {})

    h1 = {
        "run_id": RESUMED,
        "run_name": run.get("name"),
        "run_conclusion": run.get("conclusion"),
        "run_head_sha": run.get("head_sha"),
        "run_created_at": run.get("created_at"),
        "run_updated_at": run.get("updated_at"),
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "team_job": {
            "id": team.get("id"),
            "conclusion": team.get("conclusion"),
            "started_at": team.get("started_at"),
            "completed_at": team.get("completed_at"),
            "failed_steps": failed_team,
            "run_lane_cycle_step_conclusion": tsteps.get("Run lane cycle"),
            "validate_state_step_conclusion":
                tsteps.get("Validate active MVP producer state"),
            "clean_junk_step_conclusion": tsteps.get("Clean generated junk"),
            "write_scope_step_conclusion": tsteps.get("Enforce lane write scope"),
            "persist_snapshot_step_conclusion": tsteps.get("Persist team snapshot"),
            "all_step_conclusions": tsteps,
        },
        "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                      "status": audit.get("status")},
        "integrate_job": {"id": integ.get("id"), "conclusion": integ.get("conclusion")},
        "resilience_job": {"id": resil.get("id"), "conclusion": resil.get("conclusion")},
        "no_audit_ref": not audit_ref_present,
        "resumed_refs_present": refs_for_resumed,
        "resumed_team_ref_head": team_ref_head,
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "capture_manifest_sha256": sha256_file(CAPTURE_DIR / "MANIFEST.json"),
        "capture_limitations": manifest.get("limitations", []),
        "unauthenticated_team_log_probe_http_status":
            ((manifest.get("files") or {}).get(
                f"logs_probe_team_job_{TEAM_JOB}_unauth.txt") or {}).get("http_status"),
        "log": {
            "artifact": extract_rel,
            "sha256": sha256_file(REPO / extract_rel),
            "source_log_sha256": log_meta.get("sha256"),
            "source_log_bytes": log_meta.get("bytes"),
            "source_log_line_count": log_meta.get("line_count"),
            "full_bytes_committed": log_meta.get("full_bytes_committed"),
            "credential_material_absent": log_meta.get("credential_material_absent"),
            "signature_lines": {
                "resume_from_env_last": resume_env[-1] if resume_env else None,
                "require_delta_exports_present": len(require_delta) >= 1,
                "require_delta_export_last": require_delta[-1] if require_delta else None,
                "zero_delta_error_last": zero,
                "exit_67_last": exit67,
                "working_tree_clean_last": clean,
                "branch_switched_last": branch,
                "quoted_work_quantum_warning_count": len(quoted_wq),
                "quoted_work_quantum_max_line": max(
                    [x["line_no"] for x in quoted_wq], default=None),
                "quoted_exit_78_count": len(quoted_78),
                "quoted_work_quantum_lines_before_final_signature": (
                    all(x["line_no"] < (zero or {}).get("line_no", 0)
                        for x in quoted_wq) if quoted_wq and zero else False),
                "last_two_step_outcome_lines": last_two_outcomes,
                "provider_usage_limit_count": len(sig.get("provider_usage_limit") or []),
            },
        },
        "annotations": {
            "failure_messages": ann_failure_msgs,
            "warning_messages": ann_warning_msgs,
            "real_failure_signature_present": (
                "LEX_ZERO_DELTA_REPAIR" in ann_failure_msgs
                and any("exit code 67" in m for m in ann_failure_msgs)),
            "quoted_predecessor_warning_annotation_present": any(
                "LEX_WORK_QUANTUM_EXPIRED" in m for m in ann_warning_msgs),
        },
        "predecessor_audit_context": {
            "context_run_id": PREDECESSOR,
            "audit_job_id": 154963573105,
            "audit_job_conclusion": pred_audit_job.get("conclusion"),
            "log_sha256": (pred_extract.get("log") or {}).get("sha256"),
            "log_bytes": (pred_extract.get("log") or {}).get("bytes"),
            "log_lines": (pred_extract.get("log") or {}).get("line_count"),
            "provider_usage_limit_present": bool(
                pred_sig.get("provider_usage_limit")),
            "agent_failed_rc1_present": bool(pred_sig.get("agent_failed_rc1")),
            "exit_1_present": bool(pred_sig.get("exit_1")),
            "required_within_chain_provenance": True,
        },
        "diagnosis": "ZERO_DELTA_GUARD_RC67_UNDER_LEX_REQUIRE_DELTA",
        "diagnosis_confidence": "LOG_PROVEN",
        "diagnosis_basis": (
            "REST run 50244280745 concluded failure: team job 154964080138 "
            "failure only at 'Run lane cycle', 'Validate active MVP producer "
            "state' and 'Enforce lane write scope' SKIPPED, 'Clean generated "
            "junk' and 'Persist team snapshot' success; audit 154966037892 and "
            "integrate 154966038246 skipped; resilience 154966036600 success. "
            "The committed team-job log signature extract (source log 272322 "
            "bytes / 2784 lines, sha256 8e75e307...) records the workflow's "
            "'export LEX_REQUIRE_DELTA=1' (evaluation lane), the agent run "
            "starting 07:00:17Z and ending 07:02:55Z, then at 07:03:02Z the "
            "wrapper's '##[error]LEX_ZERO_DELTA_REPAIR' (line 2708) and "
            "'##[error]Process completed with exit code 67.' (line 2709), "
            "followed by the always-run persist step's 'nothing to commit, "
            "working tree clean' (line 2739) and push of the unchanged "
            "snapshot 1ee9eb12. The wrapper zero-delta guard fired because "
            "LEX_REQUIRE_DELTA=1 marks the run as requiring a delta and the "
            "agent produced none. The earlier '##[warning]"
            "LEX_WORK_QUANTUM_EXPIRED' and 'exit code 78' lines (max line 984) "
            "are nested predecessor log text echoed by the agent; the final "
            "error is rc 67 and the ~167 s elapsed rules out the 2700 s work "
            "quantum. Unauthenticated team-log probe HTTP 403 recorded in "
            "manifest; log fetched with checkout credential in-process only, "
            "no credential material committed."
        ),
        "not_audit_verdict": True,
        "not_write_scope_failure": True,
        "not_mvp_state_validation_failure": True,
        "not_work_quantum_expiry": True,
        "not_provider_quota_team_death": True,
        "not_product_defect": True,
        "not_evaluation_lane_defect": True,
        "control_plane_items": [
            "The evaluation-lane workflow exports LEX_REQUIRE_DELTA=1 even on "
            "OPERATIONAL_RESUME cycles; the wrapper converts that into "
            "REPAIR_INTENT=true and enforces the rc-67 zero-delta guard. A "
            "resume whose honest conclusion is 'no change needed' therefore "
            "fails rc 67 unless it writes additive evidence artifacts. This "
            "cycle wrote additive lane artifacts; the guard itself and "
            "workflow remain untouched (.github/** outside lane scope).",
            "Because the per-job zero-delta guard fires before the workflow's "
            "post-agent validation steps, 'Validate active MVP producer state' "
            "and 'Enforce lane write scope' are still SKIPPED on rc 67, while "
            "always-run 'Persist team snapshot' pushes whatever HEAD is "
            "(unchanged snapshot 1ee9eb12 here). Intended control-plane fix: "
            "make write-scope and producer-state validation fail-closed before "
            "persist, and treat resume cycles that correctly confirm zero "
            "delta without contaminating the guard's expected resume semantics.",
            "Job annotations include the runner-interpreted nested warning "
            "'LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400\"' and failure "
            "'Process completed with exit code 78.\"' echoed from the agent's "
            "stdout quote of the predecessor log; the real failure annotations "
            "are LEX_ZERO_DELTA_REPAIR and exit code 67. Do not mistake echoed "
            "annotations for this job's exit cause.",
        ],
    }
    ok = (
        str(run.get("id")) == RESUMED
        and run.get("conclusion") == "failure"
        and str(run.get("head_sha") or "").startswith("3ce2de33")
        and team.get("id") == TEAM_JOB
        and team.get("conclusion") == "failure"
        and failed_team == ["Run lane cycle"]
        and tsteps.get("Validate active MVP producer state") == "skipped"
        and tsteps.get("Enforce lane write scope") == "skipped"
        and tsteps.get("Clean generated junk") == "success"
        and tsteps.get("Persist team snapshot") == "success"
        and audit.get("id") == 154966037892 and audit.get("conclusion") == "skipped"
        and integ.get("id") == 154966038246 and integ.get("conclusion") == "skipped"
        and resil.get("id") == 154966036600 and resil.get("conclusion") == "success"
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and team_ref_head == SNAPSHOT_HEAD
        and h1["unauthenticated_team_log_probe_http_status"] == 403
        and h1["log"]["source_log_sha256"] == TEAM_LOG_SHA
        and h1["log"]["source_log_bytes"] == TEAM_LOG_BYTES
        and h1["log"]["source_log_line_count"] == TEAM_LOG_LINES
        and h1["log"]["full_bytes_committed"] is False
        and h1["log"]["credential_material_absent"] is True
        and resume_env and "RESUME_FROM: 50239776208" in resume_env[-1]["text"]
        and require_delta and "export LEX_REQUIRE_DELTA=1" in require_delta[-1]["text"]
        and zero and zero["line_no"] == 2708
        and "##[error]LEX_ZERO_DELTA_REPAIR" in zero["text"]
        and exit67 and exit67["line_no"] == 2709
        and "exit code 67." in exit67["text"]
        and clean and clean["line_no"] == 2739
        and "nothing to commit, working tree clean" in clean["text"]
        and branch and f"cycle/core/evaluation/{RESUMED}/team" in branch["text"]
        and h1["log"]["signature_lines"]["provider_usage_limit_count"] == 0
        and h1["log"]["signature_lines"]["quoted_work_quantum_lines_before_final_signature"]
        is True
        and "LEX_ZERO_DELTA_REPAIR" in last_two_outcomes[-2]
        and "exit code 67" in last_two_outcomes[-1]
        and h1["annotations"]["real_failure_signature_present"] is True
        and h1["annotations"]["quoted_predecessor_warning_annotation_present"] is True
        and h1["predecessor_audit_context"]["audit_job_conclusion"] == "failure"
        and h1["predecessor_audit_context"]["log_sha256"] == PRED_AUDIT_LOG_SHA
        and h1["predecessor_audit_context"]["provider_usage_limit_present"] is True
        and h1["predecessor_audit_context"]["agent_failed_rc1_present"] is True
    )
    return h1, ok


# --------------------------------------------------------------------------- #
def h2_snapshot(phase: str) -> tuple[dict, bool]:
    head = git("rev-parse", "HEAD").strip()
    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    refs = state.get("evidence_refs", [])
    missing = [r for r in refs if not (REPO / r).exists()]
    dupes = len(refs) - len(set(refs))
    top_missing = [r for r in missing if "/" not in r]

    hyp = load(HYP_REL)
    freeze = load(FREEZE_REL)
    pins = freeze["descriptive_inputs_pinned"]
    hyp_sha = sha256_file(REPO / HYP_REL)
    freeze_sha = sha256_file(REPO / FREEZE_REL)
    cur_state_sha = hashlib.sha256(a).hexdigest()
    update_rec = load(STATE_UPDATE_RECORD) if exists(STATE_UPDATE_RECORD) else {}

    pin_checks = []

    def pin(name: str, path: str, expected: str, actual: str | None = None):
        act = actual if actual is not None else sha256_rel(path)
        pin_checks.append({"pin": name, "path": path, "expected": expected,
                           "actual": act, "match": act == expected})

    for name, rec in sorted(pins["lane_deliverable_pins"].items()):
        pin(f"lane_deliverable::{name}", rec["path"], rec["sha256"])
    for name, rec in sorted(pins["accepted_product_mount"].items()):
        if isinstance(rec, dict):
            pin(f"accepted_product_mount::{name}", rec.get("path"),
                rec.get("sha256"))

    snap = pins["persisted_producer_snapshot"]
    pin_checks.append({
        "pin": "persisted_producer_snapshot.head",
        "path": SNAPSHOT_HEAD,
        "expected": snap["head"],
        "actual": head,
        "match": snap["head"] == SNAPSHOT_HEAD == head,
    })
    if phase == "pre":
        twins_ok = cur_state_sha == snap["state_twins_sha256_both"] == STATE_PIN
        pin_checks.append({
            "pin": "state_twins_at_freeze.sha256_both",
            "path": STATE_PATHS[0],
            "expected": snap["state_twins_sha256_both"],
            "actual": cur_state_sha,
            "match": twins_ok,
        })
    else:
        twins_ok = (
            update_rec.get("state_sha256_before_this_run") == STATE_PIN
            == snap["state_twins_sha256_both"]
            and update_rec.get("state_sha256_after_this_run") == cur_state_sha
            and update_rec.get("twins_byte_identical_after_write") is True
        )
        pin_checks.append({
            "pin": "state_twins_before_this_run.sha256_both",
            "path": STATE_PATHS[0],
            "expected": snap["state_twins_sha256_both"],
            "actual": update_rec.get("state_sha256_before_this_run"),
            "match": twins_ok,
        })

    mount_head = git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip() \
        if (PRODUCT_MOUNT / ".git").exists() else None
    mount_clean = git("status", "--porcelain", "-uall", cwd=PRODUCT_MOUNT).strip() == "" \
        if (PRODUCT_MOUNT / ".git").exists() else False
    sp_sha = sha256_file(PRODUCT_MOUNT / "state/product.json") \
        if (PRODUCT_MOUNT / "state/product.json").is_file() else None
    leg_sha = sha256_file(PRODUCT_MOUNT / "product/query/counter_evidence_span.py") \
        if (PRODUCT_MOUNT / "product/query/counter_evidence_span.py").is_file() else None
    pin_checks += [
        {"pin": "accepted_product_mount.head", "path": str(PRODUCT_MOUNT),
         "expected": pins["accepted_product_mount"]["head"],
         "actual": mount_head,
         "match": mount_head == PRODUCT_HEAD},
        {"pin": "accepted_product_mount.state_product_json",
         "path": str(PRODUCT_MOUNT / "state/product.json"),
         "expected": PRODUCT_STATE_SHA, "actual": sp_sha,
         "match": sp_sha == PRODUCT_STATE_SHA},
        {"pin": "accepted_product_mount.counter_evidence_span_py",
         "path": str(PRODUCT_MOUNT / "product/query/counter_evidence_span.py"),
         "expected": PRODUCT_LEG_SHA, "actual": leg_sha,
         "match": leg_sha == PRODUCT_LEG_SHA},
    ]

    lsremote = git("ls-remote", "--heads", "origin")
    team_refs = [ln for ln in lsremote.splitlines()
                 if ln.rstrip().endswith(f"/cycle/core/evaluation/{RESUMED}/team")]
    team_ref_head = team_refs[0].split()[0] if team_refs else None
    audit_ref_present = any(f"/{RESUMED}/audit" in ln for ln in lsremote.splitlines())

    state_validation_ok = (state.get("direction_version") == 68
                           and state.get("cycle_status") != "INITIALIZED")
    posture = {k: state.get(k) for k in (
        "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
        "owner_decision_required", "packet_admitted")}

    gate = load(ACCEPTED_GATE) if exists(ACCEPTED_GATE) else {}
    pred_summary = load(PRED_SUMMARY) if exists(PRED_SUMMARY) else {}
    pred_pre = load(PRED_PRE) if exists(PRED_PRE) else {}
    pred_post = load(PRED_POST) if exists(PRED_POST) else {}
    pred_checks = []
    for name, path, want in (
            ("summary", PRED_SUMMARY, PRED_SUMMARY_SHA),
            ("verification_pre", PRED_PRE, PRED_PRE_SHA),
            ("verification_post", PRED_POST, PRED_POST_SHA),
            ("report", PRED_REPORT, PRED_REPORT_SHA)):
        act = sha256_rel(path)
        pred_checks.append({"record": path, "expected": want, "actual": act,
                            "match": act == want})
    pred_ok = (
        pred_summary.get("summary_verdict") == PRED_VERDICT
        and pred_pre.get("verdict") == PRED_VERDICT
        and pred_post.get("verdict") == PRED_VERDICT
        and all(c["match"] for c in pred_checks)
    )

    h2 = {
        "phase": phase,
        "head": head,
        "head_is_snapshot": head == SNAPSHOT_HEAD,
        "resumed_team_ref_head": team_ref_head,
        "resumed_team_ref_matches_head": team_ref_head == SNAPSHOT_HEAD,
        "no_audit_ref_for_resumed": not audit_ref_present,
        "twins_byte_identical": a == b,
        "state_sha256": cur_state_sha,
        "state_sha256_freeze_pin": STATE_PIN,
        "state_update_record_present": bool(update_rec),
        "evidence_refs_n_field": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "evidence_refs_missing": missing,
        "evidence_refs_missing_n": len(missing),
        "evidence_refs_top_level_missing_n": len(top_missing),
        "evidence_refs_duplicates": dupes,
        "evidence_refs_n_at_freeze": (update_rec.get("evidence_refs_total_before")
                                      if phase != "pre"
                                      else state.get("evidence_refs_n")),
        "state_direction_version": state.get("direction_version"),
        "state_cycle_status": state.get("cycle_status"),
        "state_accepted_run_id": state.get("accepted_run_id"),
        "state_continue_recommended": state.get("continue_recommended"),
        "state_audit_status": state.get("audit_status"),
        "state_validation_ok": state_validation_ok,
        "posture": posture,
        "correction_note_present": exists(CORRECTION_NOTE),
        "correction_note_referenced": CORRECTION_NOTE in refs,
        "correction_note_sha256": sha256_rel(CORRECTION_NOTE),
        "accepted_gate": {
            "path": ACCEPTED_GATE,
            "present": exists(ACCEPTED_GATE),
            "sha256": sha256_rel(ACCEPTED_GATE),
            "expected_sha256": ACCEPTED_GATE_SHA,
            "gate": gate.get("gate"),
            "safe_to_integrate": gate.get("safe_to_integrate"),
            "required_fixes": gate.get("required_fixes"),
        },
        "hypothesis": {"path": HYP_REL, "present": exists(HYP_REL),
                       "sha256": hyp_sha, "run_id": hyp.get("run_id"),
                       "resumed_snapshot_run_id":
                           hyp.get("resumed_snapshot_run_id"),
                       "snapshot_head": hyp.get("snapshot_head")},
        "freeze": {"path": FREEZE_REL, "present": exists(FREEZE_REL),
                   "sha256": freeze_sha,
                   "frozen_at_utc": freeze.get("frozen_at_utc"),
                   "freeze_run_id": freeze.get("run_id"),
                   "freeze_schema": freeze.get("schema"),
                   "frozen_before_claim_bearing_execution": (
                       freeze.get("run_id") == RUN_ID
                       and freeze.get("schema") == "lex-evaluation-freeze-record/1"
                       and isinstance(freeze.get("declaration"), str)
                       and bool(freeze.get("declaration"))
                       and freeze.get("frozen_at_utc") is not None),
                   "hypothesis_sha_matches":
                       (freeze.get("hypothesis") or {}).get("sha256") == hyp_sha},
        "freeze_input_pins": pin_checks,
        "freeze_input_pins_all_hold": all(c["match"] for c in pin_checks),
        "predecessor_pack": {
            "summary": PRED_SUMMARY,
            "summary_sha256": sha256_rel(PRED_SUMMARY),
            "summary_verdict": pred_summary.get("summary_verdict"),
            "expected_verdict": PRED_VERDICT,
            "verdict_ok": pred_ok,
            "self_hash_checks": pred_checks,
            "report_present": exists(PRED_REPORT),
        },
        "product_mount": {
            "path": str(PRODUCT_MOUNT),
            "head": mount_head,
            "head_matches_pin": mount_head == PRODUCT_HEAD,
            "clean_worktree": mount_clean,
            "state_product_json_sha256": sp_sha,
            "state_product_json_matches_pin": sp_sha == PRODUCT_STATE_SHA,
            "leg_module_sha256": leg_sha,
            "leg_module_matches_pin": leg_sha == PRODUCT_LEG_SHA,
        },
        "nested_refs_baseline": {
            "baseline_unresolved": BASELINE_UNRESOLVED,
            "baseline_top_level_unresolved": BASELINE_TOP_LEVEL_UNRESOLVED,
            "top_level_missing_n": len(top_missing),
            "missing_n": len(missing),
            "within_baseline": (len(missing) <= BASELINE_UNRESOLVED
                                and len(top_missing) == BASELINE_TOP_LEVEL_UNRESOLVED),
        },
    }
    ok = (
        h2["head_is_snapshot"]
        and h2["resumed_team_ref_matches_head"]
        and h2["twins_byte_identical"]
        and h2["evidence_refs_n_field"] == len(refs)
        and (phase == "post" or h2["evidence_refs_n_field"] == BASELINE_REFS)
        and h2["evidence_refs_missing_n"] <= BASELINE_UNRESOLVED
        and dupes == 0
        and state_validation_ok
        and state.get("accepted_run_id") == 40258497460
        and state.get("continue_recommended") is False
        and state.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
        and all(v is False for v in posture.values())
        and h2["correction_note_present"] and h2["correction_note_referenced"]
        and h2["correction_note_sha256"] == CORRECTION_SHA
        and h2["accepted_gate"]["present"]
        and h2["accepted_gate"]["gate"] == "PASS"
        and h2["accepted_gate"]["safe_to_integrate"] is True
        and h2["accepted_gate"]["required_fixes"] == []
        and h2["accepted_gate"]["sha256"] == ACCEPTED_GATE_SHA
        and h2["hypothesis"]["present"] and h2["hypothesis"]["run_id"] == RUN_ID
        and h2["hypothesis"]["resumed_snapshot_run_id"] == RESUMED
        and h2["freeze"]["present"]
        and h2["freeze"]["frozen_before_claim_bearing_execution"] is True
        and h2["freeze"]["hypothesis_sha_matches"]
        and h2["freeze_input_pins_all_hold"]
        and h2["predecessor_pack"]["verdict_ok"]
        and h2["product_mount"]["head_matches_pin"]
        and h2["product_mount"]["clean_worktree"]
        and h2["product_mount"]["state_product_json_matches_pin"]
        and h2["product_mount"]["leg_module_matches_pin"]
        and h2["nested_refs_baseline"]["top_level_missing_n"] == 0
        and h2["nested_refs_baseline"]["within_baseline"]
    )
    return h2, ok


# --------------------------------------------------------------------------- #
def h3_item2_decision() -> tuple[dict, bool]:
    g = load(ITEM2_OUT) if exists(ITEM2_OUT) else {}
    pre = g.get("preconditions") or {}
    ctrl = g.get("controls") or {}
    pkt = g.get("packet_of_record") or {}
    h3 = {
        "decision": "NOT_YET_DISCRIMINATING",
        "conditional_re_measure_executed": False,
        "artifact": ITEM2_OUT,
        "artifact_sha256": sha256_rel(ITEM2_OUT),
        "expected_sha256": ITEM2_SHA,
        "verdict": g.get("verdict"),
        "failed_controls": g.get("failed_controls"),
        "preconditions": {
            "P1_rejection_incumbent_leg_landed":
                pre.get("P1_rejection_incumbent_leg_landed"),
            "P2_full_flagship_family_regenerated":
                pre.get("P2_full_flagship_family_regenerated"),
            "P3_packet_of_record_non_vacuous":
                pre.get("P3_packet_of_record_non_vacuous"),
        },
        "deficit_roles": (g.get("set_relation_REQUIREMENT_16") or {}).get("deficit_roles"),
        "packet_of_record": {
            "verdict": pkt.get("verdict"),
            "n_scored_counter_candidates_total":
                pkt.get("n_scored_counter_candidates_total"),
            "id": "39319405429",
        },
        "C1a_execution_stability_holds":
            (ctrl.get("C1a_execution_stability") or {}).get("holds"),
        "C1b_hypothesis_currency_at_freeze_holds":
            (ctrl.get("C1b_hypothesis_currency_at_freeze") or {}).get("holds"),
        "product_mount_unchanged": (
            git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip() == PRODUCT_HEAD
            if (PRODUCT_MOUNT / ".git").exists() else False),
        "carried_forward_not_rerun": True,
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "synthetic_stand_in": False,
        "frozen_edit": False,
        "bar_moved": False,
        "serve_verdict_issued": False,
        "note": (
            "The v2 gate result of predecessor run 50239776208 is preserved "
            "unmodified and pinned; its inputs (product mount fe3e1030 clean, "
            "frozen rubrics/instrument) re-hash unchanged, so the decision "
            "carries forward. No gate instrument was re-executed this cycle."),
    }
    ok = (
        h3["artifact_sha256"] == ITEM2_SHA
        and g.get("verdict") == "NOT_YET_DISCRIMINATING"
        and g.get("failed_controls") == []
        and g.get("exit_code") == 0
        and pre.get("P1_rejection_incumbent_leg_landed") is True
        and pre.get("P2_full_flagship_family_regenerated") is False
        and pre.get("P3_packet_of_record_non_vacuous") is False
        and h3["deficit_roles"] == {"server/served": 1}
        and pkt.get("verdict") == "VACUOUS_NO_COUNTER_CANDIDATES"
        and pkt.get("n_scored_counter_candidates_total") == 0
        and h3["C1a_execution_stability_holds"] is True
        and h3["C1b_hypothesis_currency_at_freeze_holds"] is True
        and h3["product_mount_unchanged"] is True
        and g.get("falsifier_reexecuted") is False
        and g.get("d2_path_scope_probe_reexecuted") is False
        and g.get("frozen_edit") is False
        and g.get("frozen_bar_moved") is False
        and g.get("serve_verdict_issued") is False
    )
    return h3, ok


# --------------------------------------------------------------------------- #
def h4_preservation_reuse(phase: str) -> tuple[dict, bool]:
    pred_reuse = load(PRED_REUSE) if exists(PRED_REUSE) else {}
    v_label = sha256_rel("evaluation/frozen_bars/RULES_LABEL.json")
    v_geom = sha256_rel("evaluation/frozen_bars/RULES_GEOMETRY.json")
    v_inst = sha256_rel("evaluation/counter_evidence_quality_benchmark.py")
    pred_recheck = load(PRED_RECHECK) if exists(PRED_RECHECK) else {}
    v1_orig = load("results/evaluation/v68_item2_precondition_gate/50233797072.json")
    h4 = {
        "predecessor_reuse_record": {
            "path": PRED_REUSE,
            "sha256": sha256_rel(PRED_REUSE),
            "expected_sha256": PRED_REUSE_SHA,
            "multilingual_provenance_totals":
                pred_reuse.get("multilingual_provenance_totals"),
            "resume_contract_totals": pred_reuse.get("resume_contract_totals"),
            "resume_contract_prior_50233797072_deltas":
                pred_reuse.get("resume_contract_prior_50233797072_deltas"),
            "no_benchmark_rerun": pred_reuse.get("no_benchmark_rerun"),
            "no_frozen_edit": pred_reuse.get("no_frozen_edit"),
            "reuse_report_reference":
                "predecessor pack runs the committed multilingual/provenance "
                "suites unchanged (43 pass / 1 fail / 4 unsupported, per-file "
                "tuples match prior and pre-existing failure labelled); this "
                "run verifies that record by hash without re-deriving it",
        },
        "frozen_hashes": {
            "RULES_LABEL": v_label,
            "RULES_LABEL_ok": v_label == RULES_LABEL_SHA,
            "RULES_GEOMETRY": v_geom,
            "RULES_GEOMETRY_ok": v_geom == RULES_GEOMETRY_SHA,
            "instrument": v_inst,
            "instrument_ok": v_inst == INSTRUMENT_SHA,
        },
        "v68_item1": {
            "status": "PRESERVED_NOT_RE_DERIVED",
            "path": CORRECTION_NOTE,
            "sha256": sha256_rel(CORRECTION_NOTE),
            "sha_matches_pin": sha256_rel(CORRECTION_NOTE) == CORRECTION_SHA,
            "referenced_in_state":
                CORRECTION_NOTE in (load("state/evaluation.json").get(
                    "evidence_refs") or []),
        },
        "predecessor_contract_suite_recheck": {
            "record": PRED_RECHECK if exists(PRED_RECHECK) else None,
            "sha256": sha256_rel(PRED_RECHECK),
            "verdict": pred_recheck.get("verdict"),
            "n_passed": pred_recheck.get("n_passed"),
            "n_failed": pred_recheck.get("n_failed"),
            "n_unsupported": pred_recheck.get("n_unsupported"),
            "n_cases": len(pred_recheck.get("cases") or []) or sum(
                len(r.get("cases") or []) for r in pred_recheck.get("results", [])),
            "note": ("committed predecessor contract suite unchanged; executed "
                     "under evaluation.no_pytest_runner"),
        },
        "predecessor_v1_item2_preserved": {
            "path": "results/evaluation/v68_item2_precondition_gate/50233797072.json",
            "sha256": sha256_rel(
                "results/evaluation/v68_item2_precondition_gate/50233797072.json"),
            "verdict": v1_orig.get("verdict"),
        },
    }
    recheck_ok = (
        pred_recheck.get("verdict") == "SHIM_PASS"
        and pred_recheck.get("n_passed") == 12
        and pred_recheck.get("n_failed") == 0
        and pred_recheck.get("n_unsupported") == 0
    )
    ok = (
        h4["predecessor_reuse_record"]["sha256"] == PRED_REUSE_SHA
        and pred_reuse.get("multilingual_provenance_totals") == {
            "n_passed": 43, "n_failed": 1, "n_skipped": 0, "n_unsupported": 4}
        and pred_reuse.get("resume_contract_totals") == {
            "n_passed": 67, "n_failed": 6, "n_skipped": 0, "n_unsupported": 0}
        and h4["frozen_hashes"]["RULES_LABEL_ok"]
        and h4["frozen_hashes"]["RULES_GEOMETRY_ok"]
        and h4["frozen_hashes"]["instrument_ok"]
        and h4["v68_item1"]["sha_matches_pin"]
        and h4["v68_item1"]["referenced_in_state"]
        and recheck_ok
        and h4["predecessor_v1_item2_preserved"]["verdict"] == "INTEGRITY_FAILURE"
    )
    return h4, ok


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", choices=["pre", "post"], default="pre")
    args = ap.parse_args()
    phase = args.phase

    h1, ok1 = h1_orchestration()
    h2, ok2 = h2_snapshot(phase)
    h3, ok3 = h3_item2_decision()
    h4, ok4 = h4_preservation_reuse(phase)

    checks = {
        "H1_orchestration_failure_root_cause_log_proven": ok1,
        "H2_snapshot_deliverable_verifies": ok2,
        "H3_item2_precondition_NOT_YET_DISCRIMINATING": ok3,
        "H4_predecessor_reuse_and_item1_preserved": ok4,
    }
    verdict = VERDICT_PASS if all(checks.values()) else "VERIFICATION_FAILED"
    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED,
        "phase": phase,
        "generated_at_utc": now(),
        "verdict": verdict,
        "exit_code": 0 if all(checks.values()) else 1,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "hypothesis": {"path": HYP_REL, "sha256": sha256_rel(HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_rel(FREEZE_REL)},
        "H1": h1,
        "H2": h2,
        "H3": h3,
        "H4": h4,
        "no_benchmark_falsifier_d2_or_174k_run": True,
        "no_model_inference_call": True,
        "only_outbound_touch":
            "read-only git ls-remote --heads origin for ref confirmation",
        "frozen_edit": False,
        "bar_moved": False,
        "serve_verdict_issued": False,
        "posture_unchanged": True,
        "claim_ceiling": (
            f"Operational-resume verification of the persisted snapshot of run "
            f"{RESUMED}: team-job zero-delta rc-67 failure diagnosis from the "
            "captured job-log signature extract, snapshot byte integrity, v68 "
            "item-(1)/predecessor preservation and v68 item-(2) "
            "carried-forward NOT_YET_DISCRIMINATING. No quality measurement, no "
            "frozen-bar result, no serve or human-gate claim."),
    }
    out_name = (f"verification_{RUN_ID}_post_update.json" if phase == "post"
                else f"verification_{RUN_ID}.json")
    out_rel = write(out_name, record)
    print(json.dumps({"out": out_rel, "verdict": verdict,
                      "checks": checks, "failed_checks": record["failed_checks"]},
                     indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
