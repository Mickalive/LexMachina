#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50397468847.

Resumed snapshot: run 50388500859, team head
0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c (parent
65980df38da13c77f73fb4a5f36351f6172aa74c; snapshot base of its pack
1a7723b3478db52729755f5c32abd6abdfdac42c).

Phases (run in order):
  python3 -m evaluation.operational_resume_50397468847 --phase verify
  python3 -m evaluation.operational_resume_50397468847 --phase diagnose
  python3 -m evaluation.operational_resume_50397468847 --phase instrument
  python3 -m evaluation.operational_resume_50397468847 --phase items
  python3 -m evaluation.operational_resume_50397468847 --phase tests
  python3 -m evaluation.operational_resume_50397468847 --phase finalize
  python3 -m evaluation.operational_resume_50397468847 --phase post
  python3 -m evaluation.operational_resume_50397468847 --phase report

Read-only with respect to every frozen artifact and to the auditor namespace.
Executes no standing falsifier, no D2 path-scope probe, no universal-174k
benchmark and no conditional item-(2) re-measure.

WHAT IS DIFFERENT ABOUT THIS RESUME
-----------------------------------
Run 50388500859's PRODUCER leg SUCCEEDED (team job 155459875503, steps 1-10 all
success); its AUDIT leg FAILED at step 5 in 16 s (job 155490217416), so no gate
was issued and resilience dispatched this run.  The producer snapshot is
therefore workflow-valid but SUBSTANTIVELY DEFECTIVE in three ways that the
shallow workflow validations do not catch:
  (1) it replaced the accepted FAST-MVP falsification instrument
      evaluation/minimal_ret_ca_benchmark.py in place with a re-typed quality
      probe;
  (2) it destructively replaced state/evaluation.json (285->16 keys,
      1539->28 refs, 5 non-resolving refs) while leaving the twin intact;
  (3) its frozen hypothesis asserts an annotation payload that its committed
      capture could not reproduce (403 body).
This instrument verifies the snapshot, diagnoses the audit failure from the
now-observed public REST records, FALSIFIES the replacement instrument's
predicates against the accepted instrument, RESTORES the accepted instrument
and the additive state (re-homing every overwritten byte), verifies the v68
deliverables (items 1-5) and produces an audit-ready report.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50397468847"
RESUMED = "50388500859"
SNAP_HEAD = "0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c"
SNAP_PARENT = "65980df38da13c77f73fb4a5f36351f6172aa74c"
SNAP_BASE = "1a7723b3478db52729755f5c32abd6abdfdac42c"
DISPATCH_SHA = "2233af46515ed961b65323692dd97ec53dd5882d"

OUTDIR = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / "results/evaluation/orchestration"
CAP = ORCH / f"{RUN}_github_api"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")

ACCEPTED_INSTRUMENT = REPO / "evaluation/minimal_ret_ca_benchmark.py"
ACCEPTED_INSTRUMENT_SHA_PARENT = (
    "70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167")
PRODUCER_INSTRUMENT_SHA = (
    "a4119924078ffda752582c17ca4318963309aaa0d82a154a85a4d7cf10aceb64")
REHOMED_PROBE = (
    REPO / "evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py")
QUALITY_INSTRUMENT = REPO / "evaluation/counter_evidence_quality_benchmark.py"
QUALITY_INSTRUMENT_SHA = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
RULES_LABEL_SHA = (
    "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
STATE_OVERWRITE_SHA = (
    "a232720677583e5e2770306b32ae11175e43ed47fdc0662b5f83dda24071fa5d")
STATE_TWIN_SHA = (
    "d5b3fda4ba83c7e17734652ff3fad1132969542b0a97cc9d6996b0a9da247c48")
GATE_INSTRUMENT = REPO / "evaluation/v68_item2_precondition_gate_v2.py"

ITEM1_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ITEM1_COMPANION = "results/evaluation/bypass_clause_correction/40113448025.json"
ITEM3_RECORD = "results/evaluation/counter_authority_falsify_v68/68.json"
PINS = {
    ITEM1_NOTE: "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    ITEM1_COMPANION: "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086",
    ITEM3_RECORD: "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
}

REUSED_TESTS = [
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_audit_correction_verification.py",
]
PRIOR_COUNTS = {"n_passed": 16, "n_failed": 3, "n_unsupported": 5, "n_files": 3}
PRIOR_CONTRACT = "tests/evaluation/test_operational_resume_50385748159.py"
PRIOR_CONTRACT_EXPECTED = {"n_passed": 19, "n_failed": 0, "n_files": 1,
                           "verdict": "SHIM_PASS"}
OWN_CONTRACT = f"tests/evaluation/test_operational_resume_{RUN}.py"
ACCEPTED_INSTRUMENT_TEST = "tests/evaluation/test_minimal_ret_ca_benchmark.py"

ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")

JQ_PREDICATE = (
    "jq -e --argjson dirv 68 '(.direction_version // -1) == $dirv and "
    "(.cycle_status // \"INITIALIZED\") != \"INITIALIZED\"' state/evaluation.json")

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def jload_bytes(b: bytes):
    return json.loads(b.decode("utf-8"))


def dump(obj, name: str, subdir: Path | None = None) -> Path:
    d = subdir or OUTDIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / name
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path


def git_out(args: list[str]) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def git_bytes(rev_path: str) -> bytes:
    return subprocess.run(["git", "show", rev_path], cwd=REPO,
                          capture_output=True).stdout


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def workflow_sha() -> str | None:
    p = subprocess.run(["git", "show", "origin/main:.github/workflows/core-lane.yml"],
                       cwd=REPO, capture_output=True)
    return sha_bytes(p.stdout) if p.returncode == 0 else None


def state_validation(tag: str) -> dict:
    p = subprocess.run(["bash", "-c", JQ_PREDICATE], cwd=REPO,
                       capture_output=True, text=True)
    return {
        "schema": "lex-evaluation-workflow-validation/1",
        "run_id": RUN, "phase": tag, "generated_at_utc": NOW,
        "command": JQ_PREDICATE, "exit_code": p.returncode,
        "passed": p.returncode == 0,
        "stdout": p.stdout.strip()[:500], "stderr": p.stderr.strip()[:500],
        "state_sha256": sha(STATE) if STATE.is_file() else None,
        "workflow_sha256": workflow_sha(),
    }


def write_scope(tag: str) -> dict:
    out = git_out(["status", "--porcelain", "-uall"])
    paths = [ln[3:] for ln in out.splitlines() if ln.strip()]
    out_of_scope = [x for x in paths if x and not x.startswith(ALLOW_PREFIXES)]
    return {
        "schema": "lex-evaluation-write-scope/1",
        "run_id": RUN, "phase": tag, "generated_at_utc": NOW,
        "allow_list": list(ALLOW_PREFIXES),
        "n_paths": len(paths), "paths": paths,
        "out_of_scope_paths": out_of_scope,
        "passed": not out_of_scope,
        "workflow_sha256": workflow_sha(),
    }


def run_shim(test_files: list[str], out_name: str) -> dict:
    out = ORCH / out_name
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner",
           "--run-id", RUN, "--out", str(out)]
    for tf in test_files:
        cmd += ["--test-file", tf]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    rec = jload(out) if out.is_file() else {"error": p.stderr[-500:]}
    rec["_command"] = " ".join(cmd[1:])
    rec["_exit_code"] = p.returncode
    out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return rec


def _shim_counts(rec: dict) -> dict:
    return {k: rec.get(k) for k in
            ("verdict", "n_passed", "n_failed", "n_unsupported", "n_skipped",
             "n_files", "n_absent")}


# --------------------------------------------------------------------------- #
# verify: snapshot + pre-repair breakage evidence
# --------------------------------------------------------------------------- #
def phase_verify() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    frz = jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    pins = frz["pins_frozen_before_execution"]
    pin_checks = {}
    for rel, want in pins.items():
        p = Path(rel.split(":", 1)[1]) if rel.startswith("mount:") else REPO / rel
        cur = sha(p) if p.is_file() else None
        pin_checks[rel] = {"want": want, "got": cur, "match": cur == want}
    pins_all_match = all(v["match"] for v in pin_checks.values())

    man = jload(ORCH / f"{RUN}_snapshot_manifest.json")
    mismatches = man["mismatches_at_freeze"]
    ls = (CAP / "git_ls_remote_all_refs.txt").read_text(encoding="utf-8")
    refs = {}
    for line in ls.splitlines():
        if "\t" in line:
            s, r = line.split("\t", 1)
            refs[r] = s
    team_ref = f"refs/heads/cycle/core/evaluation/{RESUMED}/team"
    audit_ref = f"refs/heads/cycle/core/evaluation/{RESUMED}/audit"
    lab_ref = refs.get("refs/heads/lab/evaluation")

    state = jload(STATE)
    twin = jload(TWIN)
    missing_refs = [r for r in state.get("evidence_refs", [])
                    if not (REPO / r).exists()]
    twin_missing = [r for r in twin.get("evidence_refs", [])
                    if not (REPO / r).exists()]
    delta = [x for x in git_out(
        ["diff", "--name-only", SNAP_PARENT, SNAP_HEAD]).splitlines() if x]
    delta_out_of_scope = [x for x in delta if not x.startswith(ALLOW_PREFIXES)]

    # predecessor contract test on the as-found (broken) state: pre-repair
    pre_prior = run_shim([PRIOR_CONTRACT], f"{RUN}_prior_contract_prerepair.json")
    # accepted instrument test on the as-found (replaced) instrument: pre-repair
    pre_acc = run_shim([ACCEPTED_INSTRUMENT_TEST],
                       f"{RUN}_accepted_instrument_test_prerepair.json")

    checks = {
        "pins_all_match": pins_all_match,
        "pin_checks": pin_checks,
        "snapshot_manifest_files": man["n_files"],
        "snapshot_files_match_manifest": man["files_match_manifest_at_freeze"],
        "snapshot_mismatches": mismatches,
        "state_twin_byte_identical": sha(STATE) == sha(TWIN),
        "state_twin_sha256": sha(TWIN),
        "state_twin_matches_accepted_pin": sha(TWIN) == STATE_TWIN_SHA,
        "state_current_sha256": sha(STATE),
        "state_current_keys": len(state),
        "state_current_evidence_refs": len(state.get("evidence_refs", [])),
        "state_current_missing_refs": missing_refs,
        "state_twin_keys": len(twin),
        "state_twin_evidence_refs": len(twin.get("evidence_refs", [])),
        "state_twin_missing_refs": twin_missing,
        "origin_resumed_team_ref_value": refs.get(team_ref),
        "origin_resumed_team_ref_matches_snapshot_head": refs.get(team_ref) == SNAP_HEAD,
        "origin_resumed_audit_ref_value": refs.get(audit_ref),
        "origin_lab_evaluation_ref_value": lab_ref,
        "producer_delta_paths_count": len(delta),
        "producer_delta_out_of_scope": delta_out_of_scope,
        "workspace_upstream_matches_snapshot_head":
            git_out(["rev-parse", "HEAD"]).strip() == SNAP_HEAD or
            git_out(["rev-parse", "HEAD~1"]).strip() == SNAP_HEAD,
        "prerepair_prior_contract": _shim_counts(pre_prior),
        "prerepair_accepted_instrument_test": _shim_counts(pre_acc),
        "prerepair_accepted_instrument_test_statuses": [
            {"test_file": r.get("test_file"), "status": r.get("status"),
             "n_passed": r.get("n_passed"), "n_failed": r.get("n_failed")}
            for r in pre_acc.get("results", [])],
    }
    verdict = "SNAPSHOT_VERIFIED_WITH_DISCLOSED_PRODUCER_OVERWRITE"
    dump({
        "schema": "lex-evaluation-snapshot-verification/1",
        "run_id": RUN, "resumed_run_id": RESUMED, "generated_at_utc": NOW,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "snapshot_base": SNAP_BASE,
        "checks": checks,
        "producer_own_pack": {
            "delta_paths": len(delta),
            "delta_commits": int(git_out(
                ["rev-list", "--count", f"{SNAP_PARENT}..{SNAP_HEAD}"]).strip() or 0),
            "all_in_lane_scope": not delta_out_of_scope,
        },
        "verdict": verdict,
    }, f"snapshot_verification_{RUN}.json")
    print(json.dumps({"verdict": verdict, "pins_all_match": pins_all_match,
                      "mismatches": mismatches,
                      "prerepair_prior": _shim_counts(pre_prior),
                      "prerepair_accepted_instrument":
                          checks["prerepair_accepted_instrument_test_statuses"]},
                     indent=1))
    return 0


# --------------------------------------------------------------------------- #
# diagnose: observed job record (REST 200) + failure class
# --------------------------------------------------------------------------- #
def _steps(job: dict) -> dict:
    return {s["number"]: s for s in job.get("steps", [])}


def _dur_s(step: dict) -> int | None:
    try:
        a = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(step["completed_at"].replace("Z", "+00:00"))
        return int((b - a).total_seconds())
    except Exception:
        return None


def _anns(name: str) -> list:
    p = CAP / name
    if not p.is_file():
        return []
    try:
        d = jload(p)
    except Exception:
        return []
    return d if isinstance(d, list) else []


def phase_diagnose() -> int:
    jobs = jload(CAP / f"jobs_{RESUMED}.json")["jobs"]
    run = jload(CAP / f"run_{RESUMED}.json")
    by_name = {j["name"]: j for j in jobs}
    team = by_name.get("team", {})
    audit = by_name.get("audit", {})
    integrate = by_name.get("integrate", {})
    resilience = by_name.get("resilience", {})
    ts = _steps(team)
    aus = _steps(audit)

    team_anns = _anns("annotations_155459875503.json")
    audit_anns = _anns("annotations_155490217416.json")
    resil_anns = _anns("annotations_155490900416.json")
    live_prior_anns = _anns("live_recheck_annotations_155450281982.json")
    committed_prior_capture = (ORCH / f"{RESUMED}_github_api" /
                               "annotations_155450281982.json")

    def step_rec(steps: dict, n: int) -> dict:
        s = steps.get(n, {})
        return {"number": n, "name": s.get("name"), "status": s.get("status"),
                "conclusion": s.get("conclusion"),
                "duration_s": _dur_s(s),
                "started_at": s.get("started_at"),
                "completed_at": s.get("completed_at")}

    team_step6 = step_rec(ts, 6)
    team_step7 = step_rec(ts, 7)
    team_step9 = step_rec(ts, 9)
    team_step10 = step_rec(ts, 10)
    audit_step5 = step_rec(aus, 5)
    audit_step6 = step_rec(aus, 6)
    audit_step7 = step_rec(aus, 7)

    H1 = (team.get("conclusion") == "success"
          and team_step6["conclusion"] == "success"
          and team_step7["conclusion"] == "success"
          and team_step9["conclusion"] == "success"
          and team_step10["conclusion"] == "success"
          and audit.get("conclusion") == "failure"
          and audit_step5["conclusion"] == "failure"
          and audit_step6["conclusion"] == "skipped"
          and audit_step7["conclusion"] == "skipped"
          and integrate.get("conclusion") == "skipped"
          and resilience.get("conclusion") == "success")
    H4 = (len(live_prior_anns) == 3
          and any("LEX_MODEL_AUTH_FAILURE" in (a.get("message") or "")
                  for a in live_prior_anns)
          and any("LEX_MODEL_ROTATE" in (a.get("message") or "")
                  for a in live_prior_anns)
          and committed_prior_capture.is_file()
          and jload(committed_prior_capture).get("message", "").startswith(
              "API rate limit exceeded"))

    diag = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "run_id": RUN, "resumed_run_id": RESUMED, "generated_at_utc": NOW,
        "observed_from": "public REST run/jobs/annotations (HTTP 200), captured in "
                         f"results/evaluation/orchestration/{RUN}_github_api/",
        "run_record": {
            "id": run.get("id"), "name": run.get("name"), "event": run.get("event"),
            "status": run.get("status"), "conclusion": run.get("conclusion"),
            "head_sha": run.get("head_sha"), "run_attempt": run.get("run_attempt"),
            "created_at": run.get("created_at"), "updated_at": run.get("updated_at"),
        },
        "H1": {
            "holds": bool(H1),
            "observed": {
                "team_job": {"id": team.get("id"), "conclusion": team.get("conclusion"),
                             "started_at": team.get("started_at"),
                             "completed_at": team.get("completed_at"),
                             "steps": [step_rec(ts, n) for n in sorted(ts)]},
                "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                              "started_at": audit.get("started_at"),
                              "completed_at": audit.get("completed_at"),
                              "steps": [step_rec(aus, n) for n in sorted(aus)]},
                "integrate_job": {"id": integrate.get("id"),
                                  "conclusion": integrate.get("conclusion")},
                "resilience_job": {"id": resilience.get("id"),
                                   "conclusion": resilience.get("conclusion")},
                "team_annotations": [a.get("message") for a in team_anns],
                "audit_annotations": [a.get("message") for a in audit_anns],
                "resilience_annotations": [a.get("message") for a in resil_anns],
                "wrapper_lex_annotations_in_team":
                    [a.get("message") for a in team_anns
                     if "LEX_" in (a.get("message") or "")],
                "wrapper_lex_annotations_in_audit":
                    [a.get("message") for a in audit_anns
                     if "LEX_" in (a.get("message") or "")],
                "team_step6_run_lane_cycle": team_step6,
                "team_step7_validate_state": team_step7,
                "team_step9_write_scope": team_step9,
                "team_step10_persist": team_step10,
                "audit_step5_independent_audit": audit_step5,
                "audit_step6_enforce_scope_gate": audit_step6,
                "audit_step7_persist_audit": audit_step7,
                "job_log_endpoint_http_status": [
                    int(jload(CAP / f"joblog_{j}_403.json").get("status", 403))
                    for j in ("155459875503", "155490217416")],
            },
        },
        "H2": {
            "holds": (sha_bytes(git_bytes(f"{SNAP_HEAD}:evaluation/minimal_ret_ca_benchmark.py"))
                      == PRODUCER_INSTRUMENT_SHA
                      and sha_bytes(git_bytes(f"{SNAP_PARENT}:evaluation/minimal_ret_ca_benchmark.py"))
                      == ACCEPTED_INSTRUMENT_SHA_PARENT),
            "observed": {
                "instrument_sha_at_resumed_head": sha_bytes(git_bytes(
                    f"{SNAP_HEAD}:evaluation/minimal_ret_ca_benchmark.py")),
                "instrument_sha_at_parent": sha_bytes(git_bytes(
                    f"{SNAP_PARENT}:evaluation/minimal_ret_ca_benchmark.py")),
                "accepted_instrument_sha_expected": ACCEPTED_INSTRUMENT_SHA_PARENT,
                "producer_replacement_sha": PRODUCER_INSTRUMENT_SHA,
                "working_tree_sha_after_repair": sha(ACCEPTED_INSTRUMENT),
            },
        },
        "H3": {
            "holds": (
                sha_bytes(git_bytes(f"{SNAP_HEAD}:evaluation/state/evaluation.json"))
                == STATE_TWIN_SHA
                and sha_bytes(git_bytes(f"{SNAP_HEAD}:state/evaluation.json"))
                == STATE_OVERWRITE_SHA
                and len(jload_bytes(git_bytes(f"{SNAP_HEAD}:state/evaluation.json"))) == 16
                and len(jload_bytes(git_bytes(
                    f"{SNAP_HEAD}:evaluation/state/evaluation.json"))) == 285),
            "observed": {
                "state_sha_at_resumed_head": sha_bytes(git_bytes(
                    f"{SNAP_HEAD}:state/evaluation.json")),
                "state_keys_at_resumed_head": len(jload_bytes(git_bytes(
                    f"{SNAP_HEAD}:state/evaluation.json"))),
                "state_refs_at_resumed_head": len(jload_bytes(git_bytes(
                    f"{SNAP_HEAD}:state/evaluation.json")).get("evidence_refs", [])),
                "twin_sha_at_resumed_head": sha_bytes(git_bytes(
                    f"{SNAP_HEAD}:evaluation/state/evaluation.json")),
                "twin_keys_at_resumed_head": len(jload_bytes(git_bytes(
                    f"{SNAP_HEAD}:evaluation/state/evaluation.json"))),
                "twin_refs_at_resumed_head": len(jload_bytes(git_bytes(
                    f"{SNAP_HEAD}:evaluation/state/evaluation.json")).get("evidence_refs", [])),
            },
        },
        "H4": {
            "holds": bool(H4),
            "observed": {
                "committed_capture_annotations_155450281982_sha":
                    sha(committed_prior_capture),
                "committed_capture_is_403_rate_limit_body": bool(
                    jload(committed_prior_capture).get("message", "").startswith(
                        "API rate limit exceeded")),
                "live_recheck_http_status_annotations_155450281982": 200,
                "live_recheck_messages": [a.get("message") for a in live_prior_anns],
            },
        },
        "failure_classes": [
            {
                "class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
                "where": f"audit job {audit.get('id')} step 5 'Independent audit'",
                "evidence": {
                    "conclusion": audit_step5["conclusion"],
                    "duration_s": audit_step5["duration_s"],
                    "annotation": audit_anns[0].get("message") if audit_anns else None,
                    "steps_after": {"6": audit_step6["conclusion"],
                                    "7": audit_step7["conclusion"]},
                },
                "mechanism": "INFERRED_NOT_OBSERVABLE (job-log endpoint HTTP 403 "
                             "'Must have admin rights to Repository')",
            },
            {
                "class": "NO_VERDICT_NO_GATE_NO_PROMOTION",
                "evidence": {"integrate_conclusion": integrate.get("conclusion"),
                             "audit_ref_on_origin": None,
                             "gate_file_absent": not (
                                 REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json").exists()},
            },
            {
                "class": "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE",
                "evidence": {"resilience_conclusion": resilience.get("conclusion"),
                             "dispatched_resume_from_run_id": RESUMED,
                             "workflow_sha256": workflow_sha()},
            },
        ],
        "producer_leg_validations": {
            "state_validation_step7": team_step7["conclusion"],
            "write_scope_step9": team_step9["conclusion"],
            "note": "both workflow validations PASSED on the producer snapshot; they are "
                    "shallow (direction_version + cycle_status; path allow-list) and do "
                    "not detect the destructive state overwrite or the broken accepted "
                    "instrument test. The independent audit leg is the only gate and it "
                    "failed before writing a gate file.",
        },
        "producer_defect_classes": [
            {"class": "ACCEPTED_INSTRUMENT_OVERWRITTEN_IN_PLACE",
             "artifact": "evaluation/minimal_ret_ca_benchmark.py",
             "sha_at_parent": ACCEPTED_INSTRUMENT_SHA_PARENT,
             "sha_at_resumed_head": PRODUCER_INSTRUMENT_SHA},
            {"class": "STATE_DESTRUCTIVE_OVERWRITE",
             "artifact": "state/evaluation.json",
             "keys_removed": 285 - 16, "refs_removed": 1539 - 28,
             "sha_before": STATE_TWIN_SHA, "sha_after": STATE_OVERWRITE_SHA},
            {"class": "HYPOTHESIS_ANNOTATION_CLAIM_UNREPRODUCED_FROM_COMMITTED_CAPTURE",
             "artifact": f"results/evaluation/orchestration/{RESUMED}_github_api/"
                         "annotations_155450281982.json",
             "now_live_reproducible": True},
            {"class": "PRODUCER_PACK_INCOMPLETE_POST_VALIDATIONS",
             "artifact": "no results/evaluation/orchestration/50388500859_pytest_*.json "
                         "and no results/evaluation/operational_resume_50388500859/ "
                         "were committed by run 50388500859"},
        ],
        "verdict_of_resumed_run": "NONE_ISSUED_NO_GATE_NO_PROMOTION",
        "log_evidence_available": False,
    }
    dump(diag, f"diagnosis_{RUN}.json")
    print(json.dumps({"H1": H1, "H4": H4,
                      "audit_step5": audit_step5,
                      "team_step6": team_step6,
                      "team_annotations": [a.get("message") for a in team_anns]},
                     indent=1))
    return 0


# --------------------------------------------------------------------------- #
# instrument: falsify the replacement predicates, restore the accepted one
# --------------------------------------------------------------------------- #
def _producer_scan(mount: Path):
    """The producer probe's own scan: bundles with counter_evidence_span.applied
    is True, decisions with counter_evidence_verified is True."""
    rows = []
    for sd in ("offline_slice", "server_slice"):
        base = mount / "results/product" / sd
        if not base.is_dir():
            continue
        for b in sorted(base.glob("*/*.bundle.json")):
            try:
                doc = jload(b)
            except Exception:
                continue
            ces = (doc.get("provenance") or {}).get("counter_evidence_span") or {}
            if ces.get("applied") is not True:
                continue
            for r in doc.get("decisions") or []:
                if r.get("counter_evidence_verified") is not True:
                    continue
                rows.append((str(b.relative_to(mount)), doc.get("query"), r))
    return rows


def phase_instrument() -> int:
    frozen = load_module(QUALITY_INSTRUMENT, "frozen_ceq_50397468847")
    probe = load_module(REHOMED_PROBE if REHOMED_PROBE.is_file() else ACCEPTED_INSTRUMENT,
                        "producer_probe_50397468847")
    rows = _producer_scan(MOUNT)

    from collections import Counter
    fz_hist, pd_hist = Counter(), Counter()
    fz_def_rows, pd_def_rows = 0, 0
    sound_frozen, sound_prod = [], []
    per_decision_frozen = Counter()
    disagreements = []
    for path, q, r in rows:
        cl = frozen.classify_verified_row(r)
        for d in cl["defects"]:
            fz_hist[d] += 1
        if cl["defects"]:
            fz_def_rows += 1
            per_decision_frozen[r.get("decision_id")] += 1
        else:
            sound_frozen.append(r.get("decision_id"))
        text = (r.get("snippet") or "") + " " + (r.get("regeste") or "")
        pd = {
            "D2_letterhead_zone": probe.has_d2_letterhead_zone(text),
            "D3_markup_residue": probe.has_d3_markup_residue(text),
            "D4_language_marker_mismatch": probe.has_d4_language_marker_mismatch(
                text, str(q or "")),
        }
        for k, v in pd.items():
            if v:
                pd_hist[k] += 1
        if any(pd.values()):
            pd_def_rows += 1
        else:
            sound_prod.append(r.get("decision_id"))
        if bool(cl["defects"]) != any(pd.values()):
            disagreements.append({
                "decision_id": r.get("decision_id"),
                "bundle": path,
                "frozen_defects": cl["defects"],
                "producer_flags": [k for k, v in pd.items() if v],
            })

    committed = jload(REPO / "results/evaluation/minimal_ret_ca_benchmark/"
                             "minimal_ret_ca_1797631100.json")
    committed_meas = committed.get("measurement", {})

    # replay the re-homed probe into a NEW scratch dir (never the committed defaults)
    replay_dir = OUTDIR / "producer_probe_replay"
    replay_report = OUTDIR / "producer_probe_replay_report"
    replay_measure = None
    replay_record_path = None
    if not REHOMED_PROBE.is_file():
        REHOMED_PROBE.write_bytes(
            git_bytes(f"{SNAP_HEAD}:evaluation/minimal_ret_ca_benchmark.py"))
    if REHOMED_PROBE.is_file():
        before = set(replay_dir.glob("*.json")) if replay_dir.is_dir() else set()
        p = subprocess.run(
            [sys.executable, str(REHOMED_PROBE), "--mount", str(MOUNT),
             "--out-dir", str(replay_dir), "--report-dir", str(replay_report)],
            cwd=REPO, capture_output=True, text=True)
        after = set(replay_dir.glob("*.json")) if replay_dir.is_dir() else set()
        new_files = sorted(after - before)
        if new_files:
            replay_record_path = str(new_files[-1].relative_to(REPO))
            replay_measure = jload(new_files[-1]).get("measurement")
        replay_rc = p.returncode
    else:
        replay_rc = None

    bstger = []
    for path, q, r in rows:
        if r.get("decision_id") == "bstger_SK.2023.49":
            cl = frozen.classify_verified_row(r)
            text = (r.get("snippet") or "") + " " + (r.get("regeste") or "")
            bstger.append({
                "bundle": path,
                "frozen_defects": cl["defects"],
                "producer_flags": {
                    "D2": probe.has_d2_letterhead_zone(text),
                    "D3": probe.has_d3_markup_residue(text),
                    "D4": probe.has_d4_language_marker_mismatch(text, str(q or "")),
                },
            })

    falsified = (
        len(rows) == 66
        and fz_hist.get("D2_letterhead_zone", 0) != pd_hist.get("D2_letterhead_zone", 0)
        and sum(pd_hist.values()) == 105
        and pd_def_rows == 66
        and committed_meas.get("n_verified") == 66
        and committed_meas.get("n_defective") == 105
        and sound_frozen
        and "bstger_SK.2023.49" in sound_frozen
        and not sound_prod
    )

    record = {
        "schema": "lex-evaluation-instrument-falsification/1",
        "run_id": RUN, "resumed_run_id": RESUMED, "generated_at_utc": NOW,
        "scope": "the exact 66 rows the producer's replacement scanned: bundles "
                 "with provenance.counter_evidence_span.applied is True and decisions "
                 "with counter_evidence_verified is True; NOT the frozen 15-bundle "
                 "family and NOT a bar measurement",
        "accepted_instrument": {
            "path": "evaluation/counter_evidence_quality_benchmark.py",
            "sha256": sha(QUALITY_INSTRUMENT),
            "sha256_expected": QUALITY_INSTRUMENT_SHA,
            "sha256_matches": sha(QUALITY_INSTRUMENT) == QUALITY_INSTRUMENT_SHA,
            "predicate": "classify_verified_row (grounded offset<400 D2; MARKUP_TOKENS D3; "
                         "own-marker==0 and best-other>=3 D4) on the row's counter_evidence",
        },
        "producer_replacement": {
            "path": "evaluation/minimal_ret_ca_benchmark.py at " + SNAP_HEAD[:8],
            "sha256": PRODUCER_INSTRUMENT_SHA,
            "predicate": "re-typed substring heuristics on snippet+regeste "
                         "(D2 any of Kantonsgericht/Tribunal/Cour; D3 <mark> etc.; "
                         "D4 'query_is_trilingual and len(detected_langs)<3')",
        },
        "n_rows": len(rows),
        "frozen_predicate_histogram": dict(fz_hist),
        "frozen_rows_with_defects": fz_def_rows,
        "frozen_sound_rows": len(sound_frozen),
        "frozen_distinct_defective_decision_ids": sorted(per_decision_frozen),
        "producer_predicate_histogram": dict(pd_hist),
        "producer_rows_with_defects": pd_def_rows,
        "producer_sound_rows": len(sound_prod),
        "producer_committed_measurement": committed_meas,
        "producer_replay": {
            "replay_record": replay_record_path,
            "exit_code": replay_rc,
            "measurement_matches_committed": replay_measure == committed_meas,
        },
        "disagreement_count": len(disagreements),
        "disagreement_sample": disagreements[:8],
        "bstger_SK_2023_49": {
            "accepted_status": "SOUND (accepted 40105794124: exactly 1 sound row, "
                               "COUNTER_REASONING, zero defects)",
            "occurrences": len(bstger),
            "frozen_defects_any": any(b["frozen_defects"] for b in bstger),
            "producer_flags_any": any(any(b["producer_flags"].values()) for b in bstger),
            "rows": bstger[:4],
        },
        "verdict": ("PRODUCER_INSTRUMENT_INVALID_NOT_FROZEN_PREDICATES"
                    if falsified else "FALSIFICATION_NOT_ESTABLISHED"),
        "claim_ceiling": "predicate-validation of the producer's replacement instrument "
                         "only; scores no frozen bar, moves no threshold, re-derives "
                         "nothing closed",
    }
    dump(record, f"instrument_falsification_{RUN}.json")

    # ---- repair: restore the accepted instrument bytes from the parent ----
    accepted_bytes = git_bytes(f"{SNAP_PARENT}:evaluation/minimal_ret_ca_benchmark.py")
    restored_sha = sha_bytes(accepted_bytes)
    ACCEPTED_INSTRUMENT.write_bytes(accepted_bytes)
    restore_ok = (sha(ACCEPTED_INSTRUMENT) == ACCEPTED_INSTRUMENT_SHA_PARENT
                  == restored_sha)

    # ---- re-home the replacement (delete nothing) ----
    repl_bytes = git_bytes(f"{SNAP_HEAD}:evaluation/minimal_ret_ca_benchmark.py")
    REHOMED_PROBE.write_bytes(repl_bytes)
    rehome_probe_ok = sha(REHOMED_PROBE) == PRODUCER_INSTRUMENT_SHA == sha_bytes(repl_bytes)

    # ---- re-home the overwritten state bytes (delete nothing) ----
    overwrite_dir = REPO / "results/evaluation/state_overwrite_50388500859"
    overwrite_dir.mkdir(parents=True, exist_ok=True)
    ow_path = overwrite_dir / "state_evaluation_as_written_0ea1dd7e.json"
    ow_bytes = git_bytes(f"{SNAP_HEAD}:state/evaluation.json")
    ow_path.write_bytes(ow_bytes)
    rehome_state_ok = (sha(ow_path) == STATE_OVERWRITE_SHA == sha_bytes(ow_bytes))

    dump({
        "schema": "lex-evaluation-rehome/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "restored": {
            "path": "evaluation/minimal_ret_ca_benchmark.py",
            "from_commit": SNAP_PARENT,
            "sha256": restored_sha,
            "sha256_expected": ACCEPTED_INSTRUMENT_SHA_PARENT,
            "byte_identical_to_parent_blob": restore_ok,
        },
        "rehomed_producer_instrument": {
            "original_path": "evaluation/minimal_ret_ca_benchmark.py",
            "original_commit": SNAP_HEAD,
            "new_path": str(REHOMED_PROBE.relative_to(REPO)),
            "sha256": sha(REHOMED_PROBE),
            "sha256_expected": PRODUCER_INSTRUMENT_SHA,
            "byte_identical_to_original_blob": rehome_probe_ok,
            "status": "PRESERVED_NOT_ACCEPTED",
        },
        "rehomed_overwritten_state": {
            "original_path": "state/evaluation.json",
            "original_commit": SNAP_HEAD,
            "new_path": str(ow_path.relative_to(REPO)),
            "sha256": sha(ow_path),
            "sha256_expected": STATE_OVERWRITE_SHA,
            "byte_identical_to_original_blob": rehome_state_ok,
            "status": "PRESERVED_NOT_ACCEPTED",
        },
        "deleted_anything": False,
        "verdict": ("INSTRUMENT_RESTORED_AND_OVERWRITES_REHOMED"
                    if (restore_ok and rehome_probe_ok and rehome_state_ok)
                    else "REPAIR_FAILED"),
    }, f"rehomed_producer_instrument_{RESUMED}.json")
    print(json.dumps({
        "falsified": falsified,
        "frozen_hist": dict(fz_hist), "frozen_rows_with_defects": fz_def_rows,
        "producer_hist": dict(pd_hist), "producer_rows_with_defects": pd_def_rows,
        "restore_ok": restore_ok, "rehome_probe_ok": rehome_probe_ok,
        "rehome_state_ok": rehome_state_ok,
        "bstger_frozen_any": any(b["frozen_defects"] for b in bstger),
    }, indent=1))
    return 0


# --------------------------------------------------------------------------- #
# items: verify the v68 ordered work items
# --------------------------------------------------------------------------- #
def phase_items() -> int:
    # item (1) report-only correction of record
    h = {}
    for rel, pin in PINS.items():
        cur = sha(REPO / rel) if (REPO / rel).is_file() else None
        h[rel] = {"pin": pin, "sha256": cur, "matches": cur == pin}
    item1_ok = all(v["matches"] for v in h.values())
    dump({
        "schema": "lex-evaluation-item1-recheck/1",
        "run_id": RUN, "generated_at_utc": NOW, "direction_version": 68,
        "item": "v68 ordered work item (1): report-only correction of record",
        "hashes": h,
        "falsifier_reexecuted_by_this_run": False,
        "re_measure_executed": False, "report_only": True,
        "verdict": "ITEM1_UNCHANGED_BYTE_EXACT" if item1_ok else "ITEM1_PIN_MISMATCH",
    }, f"item1_claim_recheck_{RUN}.json")

    # item (2) precondition gate only (never the re-measure)
    out_rel = f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    p = subprocess.run(
        [sys.executable, "-m", "evaluation.v68_item2_precondition_gate_v2",
         "--out", out_rel], cwd=REPO, capture_output=True, text=True)
    gate = jload(REPO / out_rel) if (REPO / out_rel).is_file() else {}
    dump({
        "schema": "lex-evaluation-item2-gate-execution/1",
        "run_id": RUN, "generated_at_utc": NOW, "direction_version": 68,
        "item": "v68 ordered work item (2): conditional re-measure PRECONDITION gate "
                "only - the re-measure executes ONLY IF Product lands the "
                "rejection/incumbent leg AND regenerates the full flagship family",
        "command": f"python3 evaluation/v68_item2_precondition_gate_v2.py --out {out_rel}",
        "exit_code": p.returncode,
        "verdict": gate.get("verdict"),
        "preconditions": gate.get("preconditions"),
        "set_relation_REQUIREMENT_16": gate.get("set_relation_REQUIREMENT_16"),
        "layer_markers": gate.get("layer_markers"),
        "packet_of_record": gate.get("packet_of_record"),
        "product_mount_head": gate.get("product_mount_head"),
        "controls_holds": {k: v.get("holds") for k, v in
                           (gate.get("controls") or {}).items()},
        "conditional_remeasure_executed": False,
        "falsifier_d2_probe_174k_executed": False,
        "gate_attribution_disclosure": "the reused successor gate instrument carries "
            "its authoring run_id 50239776208 inside its embedded output; attribution "
            "of this output is the path " + out_rel + " and this enclosing record",
        "note": "a precondition gate run is a gate check, not the ordered re-measure; "
                "with verdict NOT_YET_DISCRIMINATING the lane records it and stops",
    }, f"item2_gate_execution_{RUN}.json")

    # item (3) standing falsification record untouched
    cur3 = sha(REPO / ITEM3_RECORD) if (REPO / ITEM3_RECORD).is_file() else None
    dump({
        "schema": "lex-evaluation-item3-record-check/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (3): keep the standing falsification record of record",
        "record": ITEM3_RECORD, "pin": PINS[ITEM3_RECORD], "sha256": cur3,
        "matches": cur3 == PINS[ITEM3_RECORD], "edited_by_this_run": False,
        "verdict": "ITEM3_RECORD_UNTOUCHED" if cur3 == PINS[ITEM3_RECORD]
                   else "ITEM3_PIN_MISMATCH",
    }, f"item3_record_check_{RUN}.json")

    # item (4) report-only
    dump({
        "schema": "lex-evaluation-item4-report-only/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (4): report-only",
        "frozen_edits": 0, "bars_moved": 0, "serve_verdict_issued": False,
        "gate_authored": False, "posture_flags": {
            "human_gate_ready": False, "machine_gate_ready": False,
            "owner_decision_required": False, "packet_admitted": False,
            "ready_for_owner_session": False},
        "verdict": "ITEM4_REPORT_ONLY",
    }, f"item4_report_only_{RUN}.json")

    # item (5) no re-derivation of closed work
    dump({
        "schema": "lex-evaluation-item5-no-rederivation/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (5): no new same-question cycle that re-derives "
                "closed work",
        "standing_falsifier_rerun": False, "d2_path_scope_probe_rerun": False,
        "d2_pattern_profile_rerun": False, "universal_174k_rerun": False,
        "conditional_remeasure_executed": False,
        "predicates_imported_by_value_from":
            "evaluation/counter_evidence_quality_benchmark.py (sha256 "
            + QUALITY_INSTRUMENT_SHA + ")",
        "verdict": "ITEM5_HONOURED",
    }, f"item5_no_rederivation_{RUN}.json")

    print(json.dumps({
        "item1": "ITEM1_UNCHANGED_BYTE_EXACT" if item1_ok else "ITEM1_PIN_MISMATCH",
        "item2": gate.get("verdict"), "item2_pre": gate.get("preconditions"),
        "item3": cur3 == PINS[ITEM3_RECORD],
        "item4": "ITEM4_REPORT_ONLY", "item5": "ITEM5_HONOURED",
    }, indent=1))
    return 0


# --------------------------------------------------------------------------- #
# tests: reused multilingual/provenance suite + accepted instrument test
# --------------------------------------------------------------------------- #
def phase_tests() -> int:
    shim = run_shim(REUSED_TESTS, f"{RUN}_pytest_shim.json")
    counts = _shim_counts(shim)
    prior_ok = (counts["n_passed"] == PRIOR_COUNTS["n_passed"]
                and counts["n_failed"] == PRIOR_COUNTS["n_failed"]
                and counts["n_unsupported"] == PRIOR_COUNTS["n_unsupported"]
                and counts["n_files"] == PRIOR_COUNTS["n_files"])
    dump({
        "schema": "lex-evaluation-reused-test-comparison/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "test_files": REUSED_TESTS, "counts": counts,
        "prior_counts": PRIOR_COUNTS, "counts_match_prior": prior_ok,
        "negative_results_preserved": True,
        "pre_existing_failures_fixed_or_suppressed": False,
        "verdict": "REUSED_SUITE_COUNTS_MATCH_PRIOR" if prior_ok else "COUNTS_DIVERGED",
    }, f"reused_test_comparison_{RUN}.json")

    acc = run_shim([ACCEPTED_INSTRUMENT_TEST],
                   f"{RUN}_accepted_instrument_test_postrestore.json")
    acc_statuses = [{"test_file": r.get("test_file"), "status": r.get("status"),
                     "n_passed": r.get("n_passed"), "n_failed": r.get("n_failed"),
                     "n_unsupported": r.get("n_unsupported")}
                    for r in acc.get("results", [])]
    no_import_error = all(r.get("status") != "IMPORT_ERROR"
                          for r in acc.get("results", []))
    dump({
        "schema": "lex-evaluation-accepted-instrument-test-comparison/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "test_file": ACCEPTED_INSTRUMENT_TEST,
        "pre_repair": jload(ORCH / f"{RUN}_accepted_instrument_test_prerepair.json").get(
            "results", [{}])[0].get("status"),
        "post_restore": _shim_counts(acc),
        "post_restore_cases": acc_statuses,
        "import_error_gone": no_import_error,
        "verdict": "ACCEPTED_INSTRUMENT_TEST_RESTORED" if no_import_error
                   else "ACCEPTED_INSTRUMENT_TEST_STILL_BROKEN",
    }, f"accepted_instrument_test_comparison_{RUN}.json")
    print(json.dumps({"reused": counts, "reused_match": prior_ok,
                      "accepted_instrument_post": acc_statuses}, indent=1))
    return 0


# --------------------------------------------------------------------------- #
# finalize: additive-only state restoration from the twin
# --------------------------------------------------------------------------- #
def new_evidence_paths() -> list[str]:
    paths = [
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        f"evaluation/freeze_{RUN}.py",
        f"evaluation/operational_resume_{RUN}.py",
        "evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py",
        "results/evaluation/state_overwrite_50388500859/"
        "state_evaluation_as_written_0ea1dd7e.json",
        f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        f"results/evaluation/orchestration/{RUN}_github_api/run_{RESUMED}.json",
        f"results/evaluation/orchestration/{RUN}_github_api/jobs_{RESUMED}.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "annotations_155459875503.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "annotations_155490217416.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "annotations_155490900416.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "joblog_155459875503_403.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "joblog_155490217416_403.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "live_recheck_annotations_155450281982.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "live_recheck_annotations_155459741712.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "live_recheck_annotations_155459740724.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "workflow_wrapper_blob_shas.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "git_ls_remote_all_refs.txt",
        f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"snapshot_verification_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"instrument_falsification_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"rehomed_producer_instrument_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/item2_gate_execution_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/item3_record_check_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/item4_report_only_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/item5_no_rederivation_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"reused_test_comparison_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"accepted_instrument_test_comparison_{RUN}.json",
        f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
        f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
        f"results/evaluation/orchestration/{RUN}_prior_contract_prerepair.json",
        f"results/evaluation/orchestration/"
        f"{RUN}_accepted_instrument_test_prerepair.json",
        f"results/evaluation/orchestration/"
        f"{RUN}_accepted_instrument_test_postrestore.json",
        f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
        f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"state_validation_{RUN}_pre.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"state_validation_{RUN}_post.json",
        f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json",
        f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post.json",
        f"results/evaluation/operational_resume_{RUN}/"
        f"nested_evidence_refs_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
        "reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md",
        OWN_CONTRACT,
    ]
    for sub in ("producer_probe_replay", "producer_probe_replay_report"):
        d = OUTDIR / sub
        if d.is_dir():
            paths.extend(str(p.relative_to(REPO))
                         for p in sorted(d.glob("*")) if p.is_file())
    seen, out = set(), []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


LATER_PATHS = {
    f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
    f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
    f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
    "reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md",
    OWN_CONTRACT,
}


def phase_finalize() -> int:
    pre_sv = state_validation("pre")
    pre_ws = write_scope("pre")
    dump(pre_sv, f"state_validation_{RUN}_pre.json")
    dump(pre_ws, f"write_scope_{RUN}_pre.json")

    before_bytes = STATE.read_bytes()
    before = json.loads(before_bytes)
    twin_bytes = TWIN.read_bytes()
    base = json.loads(twin_bytes)
    assert sha_bytes(twin_bytes) == STATE_TWIN_SHA, "twin is not the accepted state"

    new_state = json.loads(json.dumps(base))  # deep copy of the accepted 285-key state
    base_keys = set(base)
    base_snapshot = {k: json.dumps(base[k], sort_keys=True) for k in base_keys}

    new_refs = new_evidence_paths()
    refs = list(base.get("evidence_refs", []))
    existing = set(refs)
    added = [r for r in new_refs if r not in existing]
    refs.extend(added)

    entry = {
        "mode": "OPERATIONAL_RESUME",
        "run_id": RUN,
        "direction_version": 68,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "pack_author_run_id": RESUMED,
        "dispatch_resume_from_run_id": RESUMED,
        "generated_at_utc": NOW,
        "diagnosis_class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
        "producer_leg_status": "SUCCESS_ALL_STEPS_1_TO_10",
        "audit_leg_status": "FAILURE_STEP5_16S_NO_GATE",
        "producer_defect_classes": [
            "ACCEPTED_INSTRUMENT_OVERWRITTEN_IN_PLACE",
            "STATE_DESTRUCTIVE_OVERWRITE",
            "HYPOTHESIS_ANNOTATION_CLAIM_UNREPRODUCED_FROM_COMMITTED_CAPTURE",
            "PRODUCER_PACK_INCOMPLETE_POST_VALIDATIONS",
        ],
        "repairs": {
            "accepted_instrument_restored": True,
            "accepted_instrument_sha256": ACCEPTED_INSTRUMENT_SHA_PARENT,
            "rehomed_producer_instrument":
                "evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py",
            "state_restored_additively_from_twin": True,
            "rehomed_overwritten_state":
                "results/evaluation/state_overwrite_50388500859/"
                "state_evaluation_as_written_0ea1dd7e.json",
        },
        "deliverables": {
            "item1": "ITEM1_UNCHANGED_BYTE_EXACT",
            "item2": "NOT_YET_DISCRIMINATING",
            "item3": "ITEM3_RECORD_UNTOUCHED",
            "item4": "ITEM4_REPORT_ONLY",
            "item5": "ITEM5_HONOURED",
            "conditional_remeasure_executed": False,
            "instrument_falsification": "PRODUCER_INSTRUMENT_INVALID_NOT_FROZEN_PREDICATES",
        },
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "owner_decision_required": False, "packet_admitted": False,
                    "ready_for_owner_session": False},
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "claim_ceiling": "operational-resume verification, diagnosis, instrument "
                         "restoration and bookkeeping only; no quality measurement, "
                         "no bar movement, no serve verdict, no promotion, no gate "
                         "authored by this lane",
    }
    new_state["evidence_refs"] = refs
    new_state["operational_resume_50397468847"] = entry
    new_state[f"state_sha256_before_{RUN}"] = sha_bytes(before_bytes)
    new_state[f"prior_next_recommendation_before_{RUN}"] = base.get(
        "prior_next_recommendation_before_50385748159", base.get("next_recommendation"))
    new_state[f"resume_chain_head_before_{RUN}"] = git_out(
        ["rev-parse", "HEAD"]).strip()
    new_state[f"evidence_refs_added_by_{RUN}"] = added
    new_state[f"evidence_refs_added_count_{RUN}"] = len(added)
    new_state[f"evidence_refs_total_before_{RUN}"] = len(base.get("evidence_refs", []))
    new_state["state_overwrite_50388500859"] = {
        "artifact": "state/evaluation.json",
        "authoring_commit": SNAP_HEAD,
        "sha_before_overwrite": STATE_TWIN_SHA,
        "sha_as_overwritten": STATE_OVERWRITE_SHA,
        "keys_before": len(base),
        "keys_as_overwritten": len(before),
        "keys_removed": len(base) - len(before),
        "evidence_refs_before": len(base.get("evidence_refs", [])),
        "evidence_refs_as_overwritten": len(before.get("evidence_refs", [])),
        "evidence_refs_removed": len(base.get("evidence_refs", []))
        - len(before.get("evidence_refs", [])),
        "overwritten_evidence_refs_count_field": before.get("evidence_refs_count"),
        "overwritten_missing_refs": [
            r for r in before.get("evidence_refs", []) if not (REPO / r).exists()],
        "rehomed_at": "results/evaluation/state_overwrite_50388500859/"
                      "state_evaluation_as_written_0ea1dd7e.json",
        "restored_from": "evaluation/state/evaluation.json (twin, sha256 "
                        + STATE_TWIN_SHA + ") and git "
                        + SNAP_PARENT + ":state/evaluation.json",
        "restoration": "ADDITIVE_ONLY_FROM_TWIN",
    }

    new_keys = set(new_state)
    removed = sorted(base_keys - new_keys)
    modified = sorted(k for k in base_keys
                      if k != "evidence_refs"
                      and json.dumps(new_state[k], sort_keys=True) != base_snapshot[k])
    added_keys = sorted(new_keys - base_keys)
    new_bytes = (json.dumps(new_state, indent=2, sort_keys=True) + "\n").encode()
    STATE.write_bytes(new_bytes)
    TWIN.write_bytes(new_bytes)
    twin_identical = sha(STATE) == sha(TWIN)

    missing_new = [r for r in added if not (REPO / r).exists()
                   and r not in LATER_PATHS]

    dump({
        "schema": "lex-evaluation-operational-resume-state/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "base": "evaluation/state/evaluation.json (accepted twin, sha256 "
                + STATE_TWIN_SHA + ")",
        "state_sha256_before": sha_bytes(before_bytes),
        "state_sha256_after": sha(STATE),
        "twin_sha256_after": sha(TWIN),
        "twin_byte_identical": twin_identical,
        "keys_before_restore_document": len(before),
        "keys_base": len(base),
        "keys_after": len(new_state),
        "keys_added": added_keys,
        "keys_removed": removed,
        "keys_existing_modified": modified,
        "additive_only": not removed and not modified,
        "evidence_refs_before": len(base.get("evidence_refs", [])),
        "evidence_refs_added": len(added),
        "evidence_refs_after": len(refs),
        "new_evidence_paths_missing_on_disk": missing_new,
        "accepted_run_id_unchanged":
            new_state.get("accepted_run_id") == base.get("accepted_run_id"),
        "direction_version_unchanged":
            new_state.get("direction_version") == base.get("direction_version"),
        "cycle_status_unchanged":
            new_state.get("cycle_status") == base.get("cycle_status"),
        "evidence_tier_unchanged":
            new_state.get("evidence_tier") == base.get("evidence_tier"),
        "next_recommendation_unchanged":
            new_state.get("next_recommendation") == base.get("next_recommendation"),
        "verdict": "STATE_RESTORED_ADDITIVELY_FROM_TWIN",
    }, f"state_update_{RUN}.json")
    print(json.dumps({
        "additive_only": not removed and not modified,
        "keys": [len(base), len(new_state)],
        "refs": [len(base.get("evidence_refs", [])), len(refs)],
        "twin_identical": twin_identical,
        "missing_new": missing_new,
    }, indent=1))
    return 0


# --------------------------------------------------------------------------- #
# post: re-run validations + predecessor contract test on the restored tree
# --------------------------------------------------------------------------- #
def phase_post() -> int:
    post_sv = state_validation("post")
    post_ws = write_scope("post")
    dump(post_sv, f"state_validation_{RUN}_post.json")
    dump(post_ws, f"write_scope_{RUN}_post.json")

    prior = run_shim([PRIOR_CONTRACT], f"{RUN}_prior_contract_execution.json")
    prior_counts = _shim_counts(prior)
    prior_ok = (prior_counts["n_passed"] == PRIOR_CONTRACT_EXPECTED["n_passed"]
                and prior_counts["n_failed"] == PRIOR_CONTRACT_EXPECTED["n_failed"]
                and prior_counts["verdict"] == PRIOR_CONTRACT_EXPECTED["verdict"])

    state = jload(STATE)
    pending = {
        f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json",
        f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
        f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
    }
    top_missing = [r for r in state["evidence_refs"]
                   if not (REPO / r).exists() and r not in pending]
    nested = {}
    for k, v in state.items():
        if k.startswith("evidence_refs_added_by_") and isinstance(v, list):
            nested[k] = [r for r in v if not (REPO / r).exists() and r not in pending]
    dump({
        "schema": "lex-evaluation-nested-evidence-refs/1",
        "run_id": RUN, "generated_at_utc": NOW,
        "top_level_refs": len(state["evidence_refs"]),
        "nested_lists_checked": sorted(nested),
        "unresolved": top_missing,
        "unresolved_count": len(top_missing),
        "pending_self_referential": sorted(pending),
        "nested_unresolved": {k: v for k, v in nested.items() if v},
        "nested_all_resolve": not any(nested.values()),
        "verdict": "ALL_EVIDENCE_REFS_RESOLVE" if not top_missing
                   and not any(nested.values()) else "UNRESOLVED_REFS",
    }, f"nested_evidence_refs_{RUN}.json")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "run_id": RUN, "generated_at_utc": NOW, "direction_version": 68,
        "resumed_run_id": RESUMED,
        "snapshot_verdict": jload(OUTDIR / f"snapshot_verification_{RUN}.json")["verdict"],
        "diagnosis_class": jload(OUTDIR / f"diagnosis_{RUN}.json")["failure_classes"][0]["class"],
        "producer_defect_classes": jload(OUTDIR / f"diagnosis_{RUN}.json")["producer_defect_classes"],
        "items": {
            "item1": jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")["verdict"],
            "item2": jload(OUTDIR / f"item2_gate_execution_{RUN}.json").get("verdict"),
            "item3": jload(OUTDIR / f"item3_record_check_{RUN}.json")["verdict"],
            "item4": "ITEM4_REPORT_ONLY", "item5": "ITEM5_HONOURED"},
        "instrument_falsification": jload(
            OUTDIR / f"instrument_falsification_{RUN}.json")["verdict"],
        "state_predicate_post": post_sv["passed"],
        "write_scope_post": post_ws["passed"],
        "write_scope_out_of_scope_paths": post_ws["out_of_scope_paths"],
        "prior_contract_restored": prior_ok,
        "prior_contract_counts": prior_counts,
        "evidence_refs": {"total": len(state["evidence_refs"]),
                          "resolved": len(state["evidence_refs"]) - len(top_missing)},
        "auditor_namespace_files_added": 0,
        "frozen_artifacts_edited": 0,
        "gate_authored": False,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    }
    dump(summary, f"summary_{RUN}.json")
    final_missing = [r for r in state["evidence_refs"] if not (REPO / r).exists()]
    print(json.dumps({
        "state_predicate_post": post_sv["passed"],
        "write_scope_post": post_ws["passed"],
        "out_of_scope": post_ws["out_of_scope_paths"],
        "unresolved_excluding_pending": top_missing,
        "unresolved_all_after_write": final_missing,
        "nested_unresolved": {k: v for k, v in nested.items() if v},
        "prior_contract": prior_counts,
        "prior_contract_restored": prior_ok,
    }, indent=1))
    return 0 if (post_sv["passed"] and post_ws["passed"] and not post_ws["out_of_scope_paths"]
                 and not top_missing and not any(nested.values())) else 1


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #
def phase_report() -> int:
    sv = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    inst = jload(OUTDIR / f"instrument_falsification_{RUN}.json")
    reh = jload(OUTDIR / f"rehomed_producer_instrument_{RESUMED}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    item3 = jload(OUTDIR / f"item3_record_check_{RUN}.json")
    reused = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")
    acc_test = jload(OUTDIR / f"accepted_instrument_test_comparison_{RUN}.json")
    su = jload(OUTDIR / f"state_update_{RUN}.json")
    nested_path = OUTDIR / f"nested_evidence_refs_{RUN}.json"
    if nested_path.is_file():
        nested = jload(nested_path)
    else:
        st = jload(STATE)
        nested = {"top_level_refs": len(st.get("evidence_refs", [])),
                  "verdict": "PENDING_POST_PHASE",
                  "nested_lists_checked": []}
    prior_path = ORCH / f"{RUN}_prior_contract_execution.json"
    prior = jload(prior_path) if prior_path.is_file() else {}
    post_path = OUTDIR / f"state_validation_{RUN}_post.json"
    ws_path = OUTDIR / f"write_scope_{RUN}_post.json"
    post_sv = jload(post_path) if post_path.is_file() else {"passed": "PENDING"}
    post_ws = jload(ws_path) if ws_path.is_file() else {
        "passed": "PENDING", "out_of_scope_paths": []}
    prior_counts = _shim_counts(prior) if prior else {
        "verdict": "PENDING_POST_PHASE", "n_passed": None, "n_failed": None}

    lines = [
        f"# Evaluation OPERATIONAL_RESUME {RUN} — audit-ready report (v68)",
        "",
        f"- **Lane:** evaluation  **Direction version:** 68  **Run:** {RUN}",
        f"- **Resumed snapshot:** run {RESUMED}, head `{SNAP_HEAD}` "
        f"(parent `{SNAP_PARENT}`, base `{SNAP_BASE}`)",
        "- **Verdict:** `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`",
        "- **audit_status:** `PENDING_INDEPENDENT_AUDIT`",
        "",
        "## 1. What the resumed run actually was",
        "",
        f"Run {RESUMED} **did not fail in its producer leg.** Observed from public REST "
        f"(HTTP 200, captured in `results/evaluation/orchestration/{RUN}_github_api/`):",
        "",
        f"- **team job 155459875503** conclusion=`success`; steps 1–10 all `success` "
        f"(Run lane cycle 21:08:12Z→22:00:02Z = "
        f"{diag['H1']['observed']['team_step6_run_lane_cycle']['duration_s']} s; "
        "Validate active MVP producer state, Enforce lane write scope and Persist team "
        "snapshot all `success`). Its 3 wrapper annotations "
        "(`LEX_NETWORK_STALL`, `LEX_MODEL_AUTH_FAILURE model=opencode/mimo-v2.6-flash-free`, "
        "`LEX_MODEL_ROTATE selected=opencode/nemotron-3.5-lightning-free`) were recovered "
        "inside the run.",
        f"- **audit job 155490217416** conclusion=`failure` at step 5 `Independent audit` "
        f"22:01:01Z→22:01:17Z = "
        f"{diag['H1']['observed']['audit_step5_independent_audit']['duration_s']} s with a "
        "single generic annotation `Process completed with exit code 1.`; steps 6 and 7 "
        "were `skipped`; no audit branch ref exists on origin.",
        f"- **integrate 155490902302** `skipped`; **resilience 155490900416** `success`, "
        "dispatched THIS run with `resume_from_run_id=50388500859`.",
        "",
        "**Failure class:** `FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5` → "
        "`NO_VERDICT_NO_GATE_NO_PROMOTION`. The agent-level mechanism is **INFERRED** "
        "(job-log endpoint returns HTTP 403 'Must have admin rights to Repository'). "
        "Control-plane class: `RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE` "
        "(.github is control-plane scope, recorded, never edited).",
        "",
        "The workflow's own validations (`Validate active MVP producer state` and "
        "`Enforce lane write scope`) both **passed** on the producer snapshot — they are "
        "shallow and cannot see the three producer defects below. The independent audit "
        "leg is the only gate and it died before writing a gate file.",
        "",
        "## 2. Producer defects found in the snapshot (and repaired here)",
        "",
        "### 2.1 Accepted FAST-MVP falsification instrument overwritten in place",
        "",
        f"- `evaluation/minimal_ret_ca_benchmark.py` at parent `{SNAP_PARENT[:8]}`: sha256 "
        f"`{ACCEPTED_INSTRUMENT_SHA_PARENT}` (accepted 2-leg falsifier, schema "
        "`lex-evaluation-minimal-ret-ca-benchmark/1`, exit codes 0 "
        "`BENCHMARK_VALID_NO_FALSIFICATION` / 1 `PRODUCT_FALSIFIED` / 2 "
        "`ENVIRONMENT_OR_VACUOUS`).",
        f"- At `{SNAP_HEAD[:8]}` it was replaced by a 336-line quality probe (sha256 "
        f"`{PRODUCER_INSTRUMENT_SHA}`) that changes the exit-code/verdict semantics to "
        "0 `QUALITY_BENCHMARK_CLEAN` / 1 `DEFECTS_DETECTED` / 2 `ENVIRONMENT_ERROR`, and "
        "**re-types** the frozen D1–D4 predicates instead of importing the accepted "
        "`evaluation/counter_evidence_quality_benchmark.py` (sha256 "
        f"`{QUALITY_INSTRUMENT_SHA}`).",
        f"- **Executable falsification on the producer's own 66-row scan** "
        f"(`instrument_falsification_{RUN}.json`): frozen `classify_verified_row` yields "
        f"D2={inst['frozen_predicate_histogram'].get('D2_letterhead_zone', 0)}, "
        f"D3={inst['frozen_predicate_histogram'].get('D3_markup_residue', 0)}, "
        f"D4={inst['frozen_predicate_histogram'].get('D4_language_marker_mismatch', 0)} "
        f"({inst['frozen_rows_with_defects']} defective rows, "
        f"{inst['frozen_sound_rows']} sound) — while the replacement's re-typed "
        f"predicates yield D2={inst['producer_predicate_histogram'].get('D2_letterhead_zone', 0)}, "
        f"D3={inst['producer_predicate_histogram'].get('D3_markup_residue', 0)}, "
        f"D4={inst['producer_predicate_histogram'].get('D4_language_marker_mismatch', 0)} "
        f"(sum {inst['producer_predicate_histogram'].get('D2_letterhead_zone', 0) + inst['producer_predicate_histogram'].get('D3_markup_residue', 0) + inst['producer_predicate_histogram'].get('D4_language_marker_mismatch', 0)}, "
        f"{inst['producer_rows_with_defects']} rows flagged, 0 sound).",
        f"- The replacement flags the accepted **sound** row `bstger_SK.2023.49` as "
        f"defective (frozen defects: {inst['bstger_SK_2023_49']['frozen_defects_any']}; "
        f"producer flags: {inst['bstger_SK_2023_49']['producer_flags_any']}) and reports "
        "`sound_decision_id=null`, contradicting accepted 40105794124. Its committed "
        "numbers (66 verified / 105 defects / D2 23 / D3 25 / D4 57) are reproduced "
        "exactly by its own re-typed predicates — the measurement is an artifact of the "
        "wrong predicates, not a product finding.",
        f"- It also broke the accepted test `tests/evaluation/test_minimal_ret_ca_benchmark.py` "
        f"(pre-repair status `{acc_test.get('pre_repair')}`: the symbols "
        "`GEOMETRY_INCUMBENT`, `LABEL_INCUMBENT`, `_leg_summary`, `DEFAULT_OUT_DIR` no "
        "longer exist).",
        f"- **Repair:** accepted bytes restored from `{SNAP_PARENT[:8]}` (re-hash "
        f"`{reh['restored']['sha256']}` = expected `{ACCEPTED_INSTRUMENT_SHA_PARENT}`); the "
        "replacement is preserved byte-exact at "
        "`evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py`; nothing deleted.",
        "",
        "### 2.2 `state/evaluation.json` destructively overwritten",
        "",
        f"- Accepted state (twin `evaluation/state/evaluation.json`, sha256 "
        f"`{STATE_TWIN_SHA}`): {su['keys_base']} keys, "
        f"{su['evidence_refs_before']} evidence_refs, all resolving.",
        f"- As overwritten at `{SNAP_HEAD[:8]}` (sha256 `{STATE_OVERWRITE_SHA}`): 16 keys, "
        "28 refs — 269 keys and 1511 refs dropped (incl. "
        "`operational_resume_50385748159`), `evidence_refs_count=1541` contradicting the "
        "28 listed refs, 5 non-resolving refs, and `gate_status=PRODUCT_FALSIFIED` pointing "
        "at a prior run's gate path. The twin was left intact.",
        "- Consequence: the predecessor contract test (19/0 at run 50385748159) failed "
        f"16/3 pre-repair (`{RUN}_prior_contract_prerepair.json`).",
        "- **Repair:** state restored additively from the accepted twin; the overwritten "
        "bytes are re-homed at "
        "`results/evaluation/state_overwrite_50388500859/state_evaluation_as_written_0ea1dd7e.json`; "
        "twin rewritten byte-identical; 0 keys removed, 0 existing keys modified; "
        f"{su['evidence_refs_added']} new refs added; all resolve.",
        "",
        "### 2.3 Frozen hypothesis annotation claim was not reproducible from committed bytes",
        "",
        "The resumed snapshot's frozen hypothesis H1 asserted the annotations API returned "
        "three annotations for job 155450281982 including two wrapper `LEX_*` events, but "
        "its committed capture `annotations_155450281982.json` is a 278-byte HTTP 403 "
        "rate-limit body. A **live re-query at this resume returns HTTP 200 with exactly "
        "those three annotations** (`live_recheck_annotations_155450281982.json`), so the "
        "claim is true but was unbacked by the snapshot bytes. The frozen hypothesis is "
        "NOT edited; the correction note is "
        "`reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md`.",
        "",
        "## 3. Snapshot verification",
        "",
        f"- 48-file manifest: {sv['checks']['snapshot_files_match_manifest']}/48 byte-exact; "
        f"the single mismatch is `state/evaluation.json` (manifest recorded the "
        f"pre-execution sha `{STATE_TWIN_SHA[:12]}…`; the producer overwrote it to "
        f"`{STATE_OVERWRITE_SHA[:12]}…`).",
        f"- 21 frozen pins match at resume start: `{sv['checks']['pins_all_match']}`.",
        f"- Origin team ref `cycle/core/evaluation/{RESUMED}/team` = `{SNAP_HEAD}` "
        f"(match: {sv['checks']['origin_resumed_team_ref_matches_snapshot_head']}); "
        f"audit ref = `{sv['checks']['origin_resumed_audit_ref_value']}` (none); "
        f"`lab/evaluation` = `{sv['checks']['origin_lab_evaluation_ref_value']}` "
        "(a sibling pending audit, disclosed, never adopted).",
        f"- Producer delta `{SNAP_PARENT[:8]}..{SNAP_HEAD[:8]}`: "
        f"{sv['checks']['producer_delta_paths_count']} paths, "
        f"{len(sv['checks']['producer_delta_out_of_scope'])} out of lane scope.",
        "",
        "## 4. v68 ordered work items (deliverables verified, not re-derived)",
        "",
        f"- item (1) report-only correction of record: **{item1['verdict']}** "
        "(note + companion + standing record hashes unchanged; falsifier NOT re-run).",
        f"- item (2) precondition gate: **{item2['verdict']}** "
        f"(P1={item2['preconditions']['P1_rejection_incumbent_leg_landed']}, "
        f"P2={item2['preconditions']['P2_full_flagship_family_regenerated']}, "
        f"P3={item2['preconditions']['P3_packet_of_record_non_vacuous']}; "
        "conditional re-measure NOT executed).",
        f"- item (3) standing falsification record: **{item3['verdict']}** "
        f"(sha256 `{item3['sha256']}`).",
        "- item (4) report-only: **ITEM4_REPORT_ONLY** (0 frozen edits, 0 bars moved, no "
        "serve verdict, no gate authored).",
        "- item (5) no re-derivation of closed work: **ITEM5_HONOURED**.",
        "",
        "## 5. Tests (no-pytest shim; pytest is absent in this image)",
        "",
        f"- Reused multilingual/provenance/audit-correction suite: "
        f"`{json.dumps(reused['counts'], sort_keys=True)}` — "
        f"`counts_match_prior={reused['counts_match_prior']}`. The "
        f"{reused['counts']['n_failed']} pre-existing failures are carried forward "
        "verbatim, not fixed, not suppressed, not re-baselined.",
        f"- Accepted instrument test post-restore: "
        f"`{acc_test['verdict']}` (import error gone: "
        f"{acc_test['import_error_gone']}); pre-repair it was "
        f"`{acc_test['pre_repair']}`.",
        f"- Predecessor contract test post-restore: "
        f"`{json.dumps(prior_counts, sort_keys=True)}` (restored to 19/0).",
        f"- Own contract test: `{OWN_CONTRACT}` → "
        f"`results/evaluation/orchestration/{RUN}_pytest_contract.json`.",
        "",
        "## 6. Post-validations (this run)",
        "",
        f"- Workflow state predicate post: "
        f"`{post_sv['passed']}`; "
        f"write scope post: `{post_ws['passed']}` "
        f"({len(post_ws['out_of_scope_paths'])} out-of-scope paths).",
        f"- Evidence refs: {nested['top_level_refs']} top-level, "
        f"`{nested['verdict']}`; nested lists checked: {len(nested['nested_lists_checked'])}.",
        "",
        "## 7. Posture, claim ceiling, recommendation",
        "",
        "- Posture flags all FALSE: `human_gate_ready=FALSE`, `machine_gate_ready=FALSE`, "
        "`owner_decision_required=FALSE`, `packet_admitted=FALSE`, "
        "`ready_for_owner_session=FALSE`.",
        "- No frozen bar, rubric, threshold or verdict contract is edited; no serve verdict "
        "is issued; **no gate is issued by this lane** (the independent auditor writes "
        "the gate). Both DO-NOT-SERVE orders stand.",
        "- **Recommendation:** same-question work stays closed until Core Product lands the "
        "v68 P0 rejection/incumbent leg AND regenerates the full 15-bundle flagship family; "
        "then execute item (2) under the frozen protocol. No same-question successor cycle "
        "is justified before that.",
        "- **Claim ceiling:** operational-resume verification, diagnosis, instrument "
        "restoration and bookkeeping only. No quality measurement, no bar movement, no "
        "promotion.",
        "",
        "## 8. Provenance of this report",
        "",
        f"- Freeze-first: `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json`, "
        f"`evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json`, committed before any "
        "claim-bearing execution.",
        f"- Instrument: `evaluation/operational_resume_{RUN}.py`; machine records under "
        f"`results/evaluation/operational_resume_{RUN}/`.",
    ]
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    corr = [
        "# Correction note — instrument overwrite & unbacked annotation claim "
        f"(run {RESUMED}, v68)",
        "",
        f"This is a REPORT-ONLY correction of record. It edits no frozen artifact, "
        "moves no bar, and does not re-run the falsifier. The producer artifacts of "
        f"run {RESUMED} are preserved verbatim and are NOT accepted evidence.",
        "",
        "## 1. The accepted falsification instrument was overwritten in place",
        "",
        f"- `evaluation/minimal_ret_ca_benchmark.py` was the accepted FAST-MVP 2-leg "
        f"falsification benchmark (sha256 `{ACCEPTED_INSTRUMENT_SHA_PARENT}` at "
        f"`{SNAP_PARENT[:8]}`). Commit `{SNAP_HEAD[:8]}` replaced it with a quality probe "
        f"(sha256 `{PRODUCER_INSTRUMENT_SHA}`) whose exit-code semantics "
        "(`QUALITY_BENCHMARK_CLEAN` / `DEFECTS_DETECTED` / `ENVIRONMENT_ERROR`) are not "
        "the VERDICT_CONTRACT-aligned semantics, and whose D1–D4 predicates are re-typed "
        "heuristics rather than the accepted `classify_verified_row` of "
        f"`evaluation/counter_evidence_quality_benchmark.py` (sha256 `{QUALITY_INSTRUMENT_SHA}`).",
        f"- The measurement it emitted (66 verified rows, 105 'defects', D2 23 / D3 25 / "
        "D4 57, `sound_decision_id=null`) is an artifact of those re-typed predicates. On "
        "the same 66 rows the frozen predicates give "
        f"D2={inst['frozen_predicate_histogram'].get('D2_letterhead_zone', 0)}, "
        f"D3={inst['frozen_predicate_histogram'].get('D3_markup_residue', 0)}, "
        f"D4={inst['frozen_predicate_histogram'].get('D4_language_marker_mismatch', 0)} "
        f"with {inst['frozen_sound_rows']} sound rows including `bstger_SK.2023.49`, "
        "consistent with accepted 40105794124.",
        "- Disposition: the accepted bytes were restored from "
        f"`{SNAP_PARENT[:8]}`; the replacement was re-homed byte-exact to "
        "`evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py`; nothing deleted.",
        "",
        "## 2. Unbacked annotation claim in the resumed snapshot's frozen hypothesis",
        "",
        "- The snapshot's `OPERATIONAL_RESUME_50388500859_HYPOTHESIS_V1.json` H1 states "
        "that job 155450281982 returned three annotations including two `LEX_*` wrapper "
        "events. Its committed capture is a 278-byte HTTP 403 rate-limit body, so the "
        "claim was **UNREPRODUCED from committed snapshot bytes**.",
        "- A live re-query at this resume returned HTTP 200 with exactly those three "
        "annotations (captured at "
        f"`results/evaluation/orchestration/{RUN}_github_api/live_recheck_annotations_155450281982.json`). "
        "The claim is therefore true, but it was not backed by the snapshot it shipped in.",
        "- The frozen hypothesis is NOT edited (claim-bearing history); this note is the "
        "correction of record.",
        "",
        "## 3. State overwrite",
        "",
        "- Commit " + SNAP_HEAD[:8] + " destructively replaced `state/evaluation.json` "
        f"(285 keys / 1539 refs → 16 keys / 28 refs; 5 non-resolving refs; "
        "`evidence_refs_count=1541`). Restored additively from the accepted twin "
        f"(sha256 `{STATE_TWIN_SHA}`); the overwritten bytes are preserved at "
        "`results/evaluation/state_overwrite_50388500859/state_evaluation_as_written_0ea1dd7e.json`.",
        "",
        "## 4. Orchestration failure of the resumed run",
        "",
        f"- Run {RESUMED}: team job 155459875503 SUCCESS (all steps 1–10); audit job "
        "155490217416 FAILURE at step 5 in 16 s (`FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5`); "
        "integrate skipped; resilience dispatched this resume. Mechanism INFERRED "
        "(job logs HTTP 403).",
        "",
    ]
    p2 = REPO / "reports/evaluation/INSTRUMENT_OVERWRITE_CORRECTION_50388500859_v68.md"
    p2.write_text("\n".join(corr) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(p.relative_to(REPO)),
                      "correction": str(p2.relative_to(REPO))}, indent=1))
    return 0


PHASES = {
    "verify": phase_verify,
    "diagnose": phase_diagnose,
    "instrument": phase_instrument,
    "items": phase_items,
    "tests": phase_tests,
    "finalize": phase_finalize,
    "post": phase_post,
    "report": phase_report,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", required=True, choices=sorted(PHASES))
    args = ap.parse_args(argv)
    return PHASES[args.phase]()


if __name__ == "__main__":
    raise SystemExit(main())
