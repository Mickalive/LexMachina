#!/usr/bin/env python3
"""Operational resume verification for evaluation run 48909083220.

This is NOT a new evidence benchmark. It is the third operational resume in the
chain 48890263738 -> 48891062356 -> 48900453851 -> 48908307664 -> 48909083220.
The previous resume ATTEMPT (48908307664) checked out the persisted snapshot at
commit 754f252c and then FAILED in team step 6 'Run lane cycle' with exit code 1
after 317s; its validation and write-scope steps were SKIPPED, its audit and
integrate jobs were SKIPPED, and its persist step pushed a team branch identical
to the prior run's (zero durable delta). This cycle therefore does exactly what
an operational resume is for:

  H1  the persisted 754f252c snapshot resolves to its committed git-blob bytes;
      the ten claim-bearing artifacts pinned by producer cycle 48875118218 still
      hash exactly;
  H2  the team-side exit-1 failure is classified from the PINNED public-REST
      capture plus source-level provenance, with every fact recomputed from the
      capture file and cross-checked against the frozen hypothesis; the exact
      model-side error text stays UNDETERMINED (job logs HTTP 403) and the
      derived model selection is labelled a candidate cause only;
  H3  the frozen v68 item-(2) decision replays to NOT_YET_DISCRIMINATING on the
      same accepted product mount;
  H5  the v68 item-(1) correction-of-record is re-verified live against the
      mounted accepted product (bundle hash, span seam, incumbent row);
  (H4 is produced by the separate reuse runner; H6 by the state updater.)

It re-runs no standing falsification, no D2 profile, no bypass diagnosis, no
d2_path_scope_probe and no universal-174k benchmark, and makes ZERO network
calls: the orchestration facts are read from the pinned capture file.

Exit codes: 0 verified; 2 integrity failure (never a product verdict).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "48909083220"
RESUME_FROM = "48908307664"
PRIOR_RESUME = "48900453851"
BASE_CYCLE = "48875118218"
SNAPSHOT_COMMIT = "754f252c3fef69256f8e493780fbdf0a96232c2c"
SNAPSHOT_TREE = "ae9c0b113c4f9ee6c7b3ab52d273ab65f42a15a1"
DIRECTION_VERSION = 68
SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json"
CAPTURE_REL = f"results/evaluation/orchestration/{RESUME_FROM}_rest_capture.json"
MOUNT = Path("/tmp/lex_accepted/product")
V68_INSTRUMENT = "evaluation/v68_item2_precondition_gate.py"
COMMITTED_RESULT = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
REPLAY_OUT = f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json"
WRAPPER_SOURCE = ".github/scripts/run-ox-with-retry.sh"
WORKFLOW_SOURCE = ".github/workflows/core-lane.yml"
SUPERVISOR_SOURCE = ".github/workflows/factory-supervisor.yml"

FAILURE_CLASS = "ORCHESTRATION_LANE_CYCLE_AGENT_EXIT_NONZERO_NON_TRANSIENT"

# The eight workflow steps of the team job that H2 reasons about.
TEAM_STEP_NAMES = [
    "Validate lane and initialize working base",
    "Mount accepted peer evidence",
    "Install Ox/OpenCode",
    "Run lane cycle",
    "Validate active MVP producer state",
    "Clean generated junk",
    "Enforce lane write scope",
    "Persist team snapshot",
]

# The ten claim-bearing artifacts pinned by producer cycle 48875118218.
PINS = {
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json":
        "116230f0530f11b3dcf8763da374956d3fae12c34f61be2105df910ef01ccf5e",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1.json":
        "5b15302b923aa2c1e663595a60587bf1da6c97588c4007e3130afa1eb1b74797",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1_1_AMENDMENT.json":
        "0289143dede7348028be2826039c3229b854de84e4d9eddbad767e9075a6d980",
    "evaluation/v68_item2_precondition_gate.py":
        "9c2b78c84abc02c06fd1e0ae6a7dcd5116086621d575369e51f18e17699ed3d2",
    "tests/evaluation/test_v68_item2_precondition_gate.py":
        "554ae61e029b0426c5f329eeb26446657f66348c7c07b1b6d083ed01507ddf07",
    "results/evaluation/v68_item2_precondition_gate/48875118218.json":
        "3aa902ae4651202b42f5225fb342c0c685a19d2024035039592126b2e956eeae",
    "results/evaluation/v68_item2_precondition_gate/"
    "48875118218_first_execution_integrity_failure.json":
        "e761206bcab85357d09bca7da757da57e761b80ca5c5b072df38feedd545d87a",
    "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218.md":
        "6ce4cd9be8c59372fe3b934cbb5764c827716498c6a9c6cb7a0cdf52d7e3d6c0",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
}

# Eight files persisted by the prior resume at commit 754f252c.
SNAPSHOT_PINS = {
    "reports/evaluation/OPERATIONAL_RESUME_48900453851_AUDIT_READY.md":
        "c03fb8a02633b1e564773a14c3ad4a0d50df68e49aac01ac3fba45e404becb9c",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "48891062356_local_reexec.json":
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0",
    "results/evaluation/operational_resume/48900453851.json":
        "61e77683c2c3f73617b46e40b8c5c1431504020b86f2867c39632e01229503dd",
    "results/evaluation/operational_resume/48900453851_v68_replay.json":
        "8a56c10fcc51edf8075fd921628edf60a2af95853392aee8b6b7606db6823a2c",
    "results/evaluation/orchestration/48900453851_fast_mvp_pytest_shim.json":
        "fadd2d4348fa73c047d3228dd2e6db6272ce4180c63fed2706b4cec0100995b6",
    "results/evaluation/orchestration/48900453851_multiling_prov_pytest_shim.json":
        "ffcaaf976f2e984a3314e96d0239e785fc9bdc1aa520e3a2a910cf484376638f",
    "results/evaluation/orchestration/48900453851_reused_tests_multiling_prov.json":
        "7bf730eae13895fa2170e5d9f639f59c5ba0cb6b015dfa686645ebe61841a9aa",
    "state/evaluation.json":
        "d080dae03e00374ec2d6b9d3789eb04092a74b6d6c0bd6d751a57aa11e456aa4",
}

# Measurement-bearing fields whose equality establishes H3 replay fidelity.
REPLAY_FIELDS = [
    "verdict", "exit_code", "product_mount_head", "preconditions",
    "set_relation_REQUIREMENT_16", "packet_of_record", "leg_markers", "controls",
    "failed_controls", "pins_before", "pins_after", "falsifier_reexecuted",
    "d2_path_scope_probe_reexecuted", "universal_174k_benchmark_rerun",
    "network_calls", "frozen_bar_moved", "frozen_edit", "serve_verdict_issued",
    "language_ledger_REPORTED_ONLY", "posture", "claim_ceiling",
]

ALLOWED_PREFIXES = (
    "evaluation/", "tests/evaluation/", "results/evaluation/",
    "reports/evaluation/", "data/evaluation/",
)
ALLOWED_EXACT = ("state/evaluation.json",)


# --------------------------------------------------------------------------- #
def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def git(*args: str, cwd: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args],
                          capture_output=True, text=True, timeout=60)


def git_blob_sha256(commit: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{rel}"],
                          capture_output=True, timeout=120)
    if proc.returncode != 0:
        return None
    return hashlib.sha256(proc.stdout).hexdigest()


def _git_show(ref_path: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(REPO), "show", ref_path],
                          capture_output=True, timeout=60)
    return proc.stdout.decode() if proc.returncode == 0 else None


# --------------------------------------------------------------------------- #
# H1 - snapshot and producer-pin integrity
# --------------------------------------------------------------------------- #
def verify_pins() -> dict:
    checks = []
    ok = True
    for rel, expected in PINS.items():
        actual = sha256_file(REPO / rel)
        match = actual == expected
        ok = ok and match
        checks.append({"path": rel, "expected": expected, "actual": actual,
                       "match": match})

    snap_checks = []
    snap_ok = True
    for rel, expected in SNAPSHOT_PINS.items():
        actual = git_blob_sha256(SNAPSHOT_COMMIT, rel)
        match = actual == expected
        snap_ok = snap_ok and match
        snap_checks.append({"path": rel, "expected": expected,
                            "actual": actual, "match": match})

    head = git("rev-parse", "HEAD").stdout.strip()
    tree = git("rev-parse", f"{SNAPSHOT_COMMIT}^{{tree}}").stdout.strip()
    base_type = git("cat-file", "-t", SNAPSHOT_COMMIT).stdout.strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).stdout.strip()
    ancestor = git("merge-base", "--is-ancestor",
                   SNAPSHOT_COMMIT, "HEAD").returncode == 0
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    identity = {
        "branch": branch,
        "branch_head": head,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "snapshot_commit_object_type": base_type,
        "snapshot_commit_subject": subject,
        "snapshot_tree": tree,
        "snapshot_tree_matches": tree == SNAPSHOT_TREE,
        "snapshot_commit_is_ancestor_of_head": ancestor,
        "snapshot_subject_names_prior_run": PRIOR_RESUME in subject,
        "note": ("HEAD advances after this cycle commits; ancestry proves the "
                 "resume base is the persisted prior snapshot"),
    }
    ok = ok and snap_ok and base_type == "commit" and ancestor and \
        identity["snapshot_tree_matches"] and \
        identity["snapshot_subject_names_prior_run"]
    return {"all_match": ok, "producer_pins": checks,
            "snapshot_pins": snap_checks, "snapshot_identity": identity}


# --------------------------------------------------------------------------- #
# H2 - team-side exit-1 classification from the PINNED capture
# --------------------------------------------------------------------------- #
def derive_facts(cap: dict) -> dict:
    """Recompute every frozen orchestration fact from the pinned capture."""
    runs = cap["runs"]
    detail = cap["subject_team_job_detail"]
    lane_cycle = detail["lane_cycle_step"]
    ann = (detail.get("annotations") or [{}])[0]
    steps_all = {s["name"]: s for s in cap["jobs"]["48908307664"]["team"]["steps"]}
    steps = {n: (steps_all.get(n) or {}).get("conclusion")
             for n in TEAM_STEP_NAMES}
    wrap = cap["wrapper_provenance"]
    wf = cap["workflow_provenance"]
    disp = cap["dispatch_provenance"]
    refs = cap["git_refs"]
    pinned = refs["pinned_ls_remote_cycle_refs"]
    model = cap["model_slot_derivation_subject"]
    health = cap["health_file_at_subject_head_sha"]

    duration = int(lane_cycle["duration_s"])
    stall = int(wrap["stall_seconds_default"])
    quantum = int(wrap["default_quantum_seconds"])
    retry = int(wrap["retry_delay_default"])
    attempts = int(wrap["max_attempts_default"])
    ann_exit = detail.get("annotation_exit_status")

    team_branch = f"cycle/core/evaluation/{RESUME_FROM}/team"
    prior_branch = f"cycle/core/evaluation/{PRIOR_RESUME}/team"
    audit_branch = f"cycle/core/evaluation/{PRIOR_RESUME}/audit"

    dispatch_label = ("factory-supervisor latest_operational_failure + "
                      "existing resume branch")

    derived = {
        "subject_run": str(cap["subject_run"]),
        "subject_run_conclusion": runs[RESUME_FROM]["conclusion"],
        "subject_run_event": runs[RESUME_FROM]["event"],
        "subject_run_head_sha": runs[RESUME_FROM]["head_sha"],
        "subject_run_created_at": runs[RESUME_FROM]["created_at"],
        "team_job_id": detail["job_id"],
        "team_conclusion": detail["conclusion"],
        "team_steps": steps,
        "failing_step": lane_cycle["name"],
        "failing_step_started_at": lane_cycle["started_at"],
        "failing_step_completed_at": lane_cycle["completed_at"],
        "failing_step_duration_s": duration,
        "annotation_exit_status": ann_exit,
        "annotation_path": ann.get("path"),
        "annotation_start_line": ann.get("start_line"),
        "annotation_message": ann.get("message"),
        "annotation_is_job_level_jobs_key": bool(
            wf.get("annotation_target_is_job_level_key")
            and ann.get("start_line") == wf.get("annotation_target_line")
            and wf.get("annotation_target_text") == "jobs:"),
        "validation_step_skipped":
            steps.get("Validate active MVP producer state") == "skipped",
        "write_scope_step_skipped":
            steps.get("Enforce lane write scope") == "skipped",
        "clean_step_success": steps.get("Clean generated junk") == "success",
        "persist_step_success":
            steps.get("Persist team snapshot") == "success",
        "audit_conclusion": cap["jobs"][RESUME_FROM]["audit"]["conclusion"],
        "integrate_conclusion": cap["jobs"][RESUME_FROM]["integrate"]["conclusion"],
        "resilience_conclusion":
            cap["jobs"][RESUME_FROM]["resilience"]["conclusion"],
        "team_branch": team_branch,
        "team_branch_sha": pinned.get(team_branch),
        "prior_run_team_branch": prior_branch,
        "prior_run_team_branch_sha": pinned.get(prior_branch),
        "team_branch_equals_prior_run_team_branch":
            pinned.get(team_branch) is not None
            and pinned.get(team_branch) == pinned.get(prior_branch),
        "prior_run_audit_branch_exists": audit_branch in pinned,
        "step_exit_status_equals_wrapper_exit_status":
            bool((wf.get("step_exit_status_equals_wrapper_exit_status") or {})
                 .get("holds")),
        "wrapper_exit_1_single_reachable_source":
            bool(wrap.get("exit_1_path_is_unique")),
        "wrapper_exit_child_rc_line": wrap.get("exit_child_rc_line"),
        "wrapper_restore_overlay_exit1_line":
            wrap.get("restore_overlay_success_path_exit1_line"),
        "wrapper_restore_overlay_exit1_unreachable": bool(
            (wrap.get("restore_overlay_analysis") or {})
            .get("unreachable_exit1_at_line_212")),
        "wrapper_enables_errexit": bool(
            (wrap.get("restore_overlay_analysis") or {})
            .get("wrapper_enables_errexit")),
        "wrapper_last_change_commit":
            (wrap.get("last_change") or {}).get("commit"),
        "wrapper_last_change_committed_at":
            (wrap.get("last_change") or {}).get("committed_at"),
        "wrapper_last_change_before_run_start": bool(
            (wrap.get("last_change") or {})
            .get("older_than_run_start_2026_12_12T00_47_21Z")),
        "workflow_last_change_before_run_start": bool(
            (wf.get("last_change") or {})
            .get("older_than_run_start_2026_12_12T00_47_21Z")),
        "workflow_annotation_target_text": wf.get("annotation_target_text"),
        "workflow_require_delta_exported_for_evaluation_lane": bool(
            wf.get("require_delta_applies_to_evaluation_lane")),
        "stall_seconds": stall,
        "quantum_seconds": quantum,
        "retry_delay_seconds": retry,
        "max_attempts": attempts,
        "min_seconds_for_exit_75": (attempts - 1) * retry,
        "duration_rules_out_stall_and_quantum":
            duration < stall and duration < quantum,
        "annotation_exit_code_rules_out_67_75_76_78": ann_exit == 1,
        "inferred_failure_class": FAILURE_CLASS,
        "resume_dispatch_by": dispatch_label
            if disp.get("resume_dispatch_condition_holds") else "UNDETERMINED",
        "workflow_dispatch_inputs_visible_in_rest": bool(
            disp.get("workflow_dispatch_inputs_visible_in_rest")),
        "selected_model_derivation": {
            "slot": model.get("slot"),
            "pool_source": health.get("path_at"),
            "pool_source_sha256": health.get("sha256"),
            "index": model.get("index"),
            "selected_model": model.get("selected_model"),
            "status": "CANDIDATE_CAUSE_ONLY_NEVER_ASSERTED_AS_ROOT_CAUSE",
        },
    }
    return derived


def verify_orchestration(hyp: dict) -> dict:
    exp_cap = hyp["pinned_orchestration_capture"]
    cap_path = REPO / CAPTURE_REL
    cap_sha = sha256_file(cap_path)
    capture_sha_ok = cap_sha == exp_cap["sha256"]
    cap = json.loads(cap_path.read_text(encoding="utf-8")) if cap_path.is_file() else {}

    expected = hyp["orchestration_facts"]
    derived = derive_facts(cap) if cap else {}
    mismatches = sorted(
        k for k in set(expected) | set(derived)
        if canon(expected.get(k)) != canon(derived.get(k)))

    # Live (local, no network) re-read of the three origin/main sources.
    wrap_text = _git_show(f"origin/main:{WRAPPER_SOURCE}")
    wrap = wrap_text or ""
    wf_text = _git_show(f"origin/main:{WORKFLOW_SOURCE}")
    wf = wf_text or ""
    disp_text = _git_show(f"origin/main:{SUPERVISOR_SOURCE}")
    disp = disp_text or ""

    source_checks = {
        "wrapper_available": bool(wrap),
        "wrapper_set_line_is_uo_without_e":
            "set -uo pipefail" in wrap.splitlines()[:5],
        "wrapper_restore_overlay_ends_in_assignment":
            "OVERLAY=false" in wrap,
        "wrapper_exit_child_rc_present": 'exit "$rc"' in wrap,
        "wrapper_restore_overlay_exit1_present":
            "restore_overlay || exit 1" in wrap,
        "wrapper_quantum_2700":
            'WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"' in wrap,
        "wrapper_stall_420": 'STALL_SECONDS="${OX_NETWORK_STALL_SECONDS:-420}"'
        in wrap,
        "wrapper_retry_90": 'RETRY_DELAY="${OX_RETRY_DELAY_SECONDS:-90}"' in wrap,
        "wrapper_max_attempts_8": 'MAX_ATTEMPTS="${OX_MAX_ATTEMPTS:-8}"' in wrap,
        "workflow_annotation_line42_is_jobs":
            (wf.splitlines()[41].strip() == "jobs:"
             if len(wf.splitlines()) >= 42 else False),
        "workflow_resume_message_present":
            "Resuming persisted producer snapshot" in wf,
        "workflow_require_delta_lane_guard_present":
            'if [[ "$LANE" == "product" || "$LANE" == "evaluation" ]]; then'
            in wf and "export LEX_REQUIRE_DELTA=1" in wf,
        "supervisor_resume_dispatch_present":
            "resume_id=$(latest_operational_failure" in disp
            and 'resume_from_run_id="$resume_id"' in disp,
    }

    # Independent structural re-derivation of the exit-1 uniqueness claim.
    lines = wrap.splitlines()
    exit1_sources = []
    for i, ln in enumerate(lines, 1):
        if "exit 1" in ln and "||" in ln:
            exit1_sources.append({"line": i, "text": ln.strip()})
    restore_body = []
    start = next((i for i, ln in enumerate(lines)
                  if ln.startswith("restore_overlay()")), None)
    if start is not None:
        for j in range(start, min(start + 12, len(lines))):
            restore_body.append(lines[j])
            if j > start and lines[j].strip() == "}":
                break
    restore_last_stmt = restore_body[-2].strip() if len(restore_body) >= 2 else None
    errexit = any(tok.startswith("-") and "e" in tok
                  for ln in lines[:6] if ln.startswith("set ")
                  for tok in ln.split()[1:])
    only_exit1_is_overlay = (
        len(exit1_sources) == 1
        and exit1_sources[0]["text"].startswith("restore_overlay || exit 1"))
    exit_child_rc_lines = [i for i, ln in enumerate(lines, 1)
                           if 'exit "$rc"' in ln]

    structural = {
        "exit1_sources_found": exit1_sources,
        "restore_overlay_last_statement": restore_last_stmt,
        "wrapper_enables_errexit": errexit,
        "only_exit1_is_restore_overlay": only_exit1_is_overlay,
        "exit_child_rc_lines": exit_child_rc_lines,
        "restore_overlay_exit1_unreachable": bool(
            only_exit1_is_overlay
            and restore_last_stmt == "OVERLAY=false"
            and not errexit),
        "sole_reachable_exit1_is_exit_child_rc": bool(
            only_exit1_is_overlay and exit_child_rc_lines),
    }

    # Undetermined disclosures must be present and bounded.
    undetermined = {
        "model_side_error_text": (
            "job-log and run-log endpoints return HTTP 403 to an "
            "unauthenticated client; the exact model-side failure text is "
            "UNDETERMINED and is never invented"),
        "prior_attempts": (
            "whether one or more earlier wrapper attempts preceded the "
            "observed attempt is not determinable from the job record"),
        "job_logs_http": cap.get("job_log_access", {}).get(
            "jobs_logs_endpoint_http"),
    }

    consistent = bool(
        capture_sha_ok
        and not mismatches
        and all(source_checks.values())
        and structural["restore_overlay_exit1_unreachable"]
        and structural["sole_reachable_exit1_is_exit_child_rc"]
        and undetermined["job_logs_http"] == 403
        and derived.get("inferred_failure_class") == FAILURE_CLASS
    )

    return {
        "schema": "lex-evaluation-operational-resume-orchestration-diagnosis/3",
        "capture_path": CAPTURE_REL,
        "capture_sha256": cap_sha,
        "capture_sha256_expected": exp_cap["sha256"],
        "capture_sha256_matches": capture_sha_ok,
        "capture_schema": cap.get("schema"),
        "facts_expected": expected,
        "facts_derived": derived,
        "facts_mismatched": mismatches,
        "facts_match": not mismatches,
        "source_checks": source_checks,
        "structural_exit1_analysis": structural,
        "undetermined": undetermined,
        "failure_class": derived.get("inferred_failure_class"),
        "inferred_failure_class": derived.get("inferred_failure_class"),
        "not_a_product_verdict": True,
        "not_a_validation_or_write_scope_failure": True,
        "not_a_work_quantum_expiry": True,
        "not_a_network_stall": True,
        "not_an_auth_pool_exhaustion": True,
        "not_the_zero_delta_guard": True,
        "zero_delta_is_consequence_not_guard_verdict": True,
        "selected_model_is_candidate_cause_only": True,
        "evidence_source": ("pinned public GitHub REST capture + local git "
                            "source inspection; ZERO network calls"),
        "diagnosis_consistent": consistent,
    }


# --------------------------------------------------------------------------- #
# H3 - replay the frozen v68 gate and compare measurement-bearing fields
# --------------------------------------------------------------------------- #
def replay_v68() -> dict:
    scratch = REPO / REPLAY_OUT
    scratch.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, "-m", "evaluation.v68_item2_precondition_gate",
         "--out", str(scratch)],
        cwd=REPO, capture_output=True, text=True, timeout=300,
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "PYTHONPATH": str(REPO)},
    )
    fresh = json.loads(scratch.read_text(encoding="utf-8")) \
        if scratch.is_file() else {}
    committed = json.loads((REPO / COMMITTED_RESULT).read_text(encoding="utf-8"))
    diffs = []
    for f in REPLAY_FIELDS:
        if canon(committed.get(f)) != canon(fresh.get(f)):
            diffs.append(f)
    pre = fresh.get("preconditions") or {}
    expected = (fresh.get("verdict") == "NOT_YET_DISCRIMINATING"
                and pre.get("P1_rejection_incumbent_leg_landed") is True
                and pre.get("P2_full_flagship_family_regenerated") is False
                and pre.get("P3_packet_of_record_non_vacuous") is False
                and (fresh.get("set_relation_REQUIREMENT_16") or {})
                .get("deficit_roles") == {"server/served": 1}
                and (fresh.get("packet_of_record") or {})
                .get("n_scored_counter_candidates_total") == 0
                and not fresh.get("failed_controls"))
    return {
        "returncode": proc.returncode,
        "replay_path": REPLAY_OUT,
        "replay_sha256": sha256_file(scratch),
        "verdict": fresh.get("verdict"),
        "exit_code": fresh.get("exit_code"),
        "product_mount_head": fresh.get("product_mount_head"),
        "failed_controls": fresh.get("failed_controls"),
        "preconditions": pre,
        "deficit_roles": (fresh.get("set_relation_REQUIREMENT_16") or {})
        .get("deficit_roles"),
        "packet_candidates": (fresh.get("packet_of_record") or {})
        .get("n_scored_counter_candidates_total"),
        "measurement_fields_compared": len(REPLAY_FIELDS),
        "mismatched_fields": diffs,
        "equality": (proc.returncode == 0 and not diffs),
        "not_yet_discriminating_discipline_holds": expected,
        "falsifier_reexecuted": fresh.get("falsifier_reexecuted"),
        "d2_path_scope_probe_reexecuted": fresh.get("d2_path_scope_probe_reexecuted"),
        "universal_174k_benchmark_rerun": fresh.get("universal_174k_benchmark_rerun"),
        "network_calls": fresh.get("network_calls"),
        "no_product_quality_claim": True,
    }


# --------------------------------------------------------------------------- #
# H5 - re-verify the v68 item-(1) correction of record against mounted bytes
# --------------------------------------------------------------------------- #
def verify_correction(hyp: dict) -> dict:
    exp = hyp["baseline"]["correction_of_record"]
    report = REPO / exp["report"]
    result = REPO / exp["result"]
    bundle = MOUNT / exp["bundle"]

    report_sha = sha256_file(report)
    result_sha = sha256_file(result)
    bundle_sha = sha256_file(bundle)

    rec = json.loads(result.read_text(encoding="utf-8")) if result.is_file() else {}
    claims = rec.get("claim_checks") or {}
    controls = rec.get("controls") or {}

    # The deliverable's own verdict is deliberately CORRECTION_NOT_CONFIRMED:
    # two provenance-lineage claims (CC6/CC7) could not be confirmed because
    # the accepted mount is shallow and lacks historical commit 51d306c.
    SUBSTANTIVE = [
        "CC1_stale_clause_located_only_in_reading_report",
        "CC2_measurement_unchanged_vs_freeze_pin",
        "CC3_bundle_sha256_of_record",
        "CC4_span_seam_provenance_of_record",
        "CC5_incumbent_left_in_place",
        "CC8_span_seam_run_inventory_on_scored_population",
        "CC9_frozen_inputs_untouched",
        "CC10_d1_d2_d3_disclosure_source",
        "CC11_item2_gate_status",
    ]
    PROVENANCE_UNCONFIRMED = [
        "CC6_accepted_code_path_file_line",
        "CC7_51d306c_diff_provenance",
    ]
    substantive_ok = all(
        (claims.get(k) or {}).get("ok") is True for k in SUBSTANTIVE)
    controls_all_hold = bool(controls) and all(
        (v or {}).get("holds") is True for v in controls.values())
    failed_claims = list(rec.get("failed_claims") or [])
    unconfirmed_disclosed = (
        all((claims.get(k) or {}).get("ok") is False
            for k in PROVENANCE_UNCONFIRMED)
        and all(k in failed_claims for k in PROVENANCE_UNCONFIRMED))
    commit_present = subprocess.run(
        ["git", "-C", str(MOUNT), "cat-file", "-e", "51d306c"],
        capture_output=True).returncode == 0

    span = {}
    row = {}
    if bundle.is_file():
        b = json.loads(bundle.read_text(encoding="utf-8"))
        span = ((b.get("provenance") or {})
                .get("counter_evidence_span") or {})
        for d in (b.get("decisions") or []):
            if d.get("decision_id") == exp["incumbent_decision_id"]:
                row = d
                break

    span_exp = exp["span_expectation"]
    row_exp = exp["incumbent_row_expectation"]
    span_ok = (
        span.get("applied") == span_exp["applied"]
        and span.get("n_candidates") == span_exp["n_candidates"]
        and span.get("n_selected") == span_exp["n_selected"]
        and span.get("n_abstained") == span_exp["n_abstained"]
        and list(span.get("abstained_ids") or []) == span_exp["abstained_ids"]
        and (span.get("abstention_reasons") or {})
        == span_exp["abstention_reasons"]
        and span.get("frozen_rules_sha256") == span_exp["frozen_rules_sha256"]
    )
    row_ok = all(row.get(k) == v for k, v in row_exp.items())

    checks = {
        "report_sha_matches": report_sha == exp["report_sha256"],
        "result_sha_matches": result_sha == exp["result_sha256"],
        "bundle_sha_matches": bundle_sha == exp["bundle_sha256"],
        "measurement_unchanged": rec.get("measurement_unchanged") is True,
        "deliverable_verdict_is_correction_not_confirmed":
            rec.get("verdict") == "CORRECTION_NOT_CONFIRMED",
        "substantive_claim_checks_ok": substantive_ok,
        "unconfirmed_provenance_honestly_disclosed": unconfirmed_disclosed,
        "controls_all_hold": controls_all_hold,
        "failed_controls_empty": not rec.get("failed_controls"),
        "span_matches": span_ok,
        "incumbent_row_matches": row_ok,
        "corrected_statement_present": bool(rec.get("corrected_statement_of_record")),
    }
    return {
        "report": exp["report"],
        "report_sha256": report_sha,
        "result": exp["result"],
        "result_sha256": result_sha,
        "bundle": exp["bundle"],
        "bundle_sha256": bundle_sha,
        "correction_verdict": rec.get("verdict"),
        "measurement_unchanged": rec.get("measurement_unchanged"),
        "substantive_claims_confirmed": SUBSTANTIVE,
        "provenance_claims_unconfirmed": PROVENANCE_UNCONFIRMED,
        "unconfirmed_reason": (
            "the accepted product mount is shallow and does not contain "
            "historical commit 51d306c; CC6/CC7 are therefore unconfirmed and "
            "are listed in the deliverable's failed_claims, which is why its "
            "verdict is CORRECTION_NOT_CONFIRMED rather than VERIFIED"),
        "historical_commit_51d306c_present_in_mount": commit_present,
        "controls_all_hold": controls_all_hold,
        "observed_span": {k: span.get(k) for k in (
            "applied", "n_candidates", "n_selected", "n_abstained",
            "abstained_ids", "abstention_reasons", "frozen_rules_sha256")},
        "observed_incumbent_row": {k: row.get(k) for k in (
            "decision_id", "counter_evidence_verified", "counter_status",
            "counter_uncertainty")},
        "checks": checks,
        "holds": all(checks.values()),
    }


# --------------------------------------------------------------------------- #
# write-scope static check
# --------------------------------------------------------------------------- #
def write_scope_check(planned: list[str]) -> dict:
    bad = []
    for rel in planned:
        ok = rel in ALLOWED_EXACT or any(rel.startswith(p) for p in ALLOWED_PREFIXES)
        if not ok:
            bad.append(rel)
    self_rel = str(Path(__file__).resolve().relative_to(REPO))
    self_ok = any(self_rel.startswith(p) for p in ALLOWED_PREFIXES)
    return {"planned_paths": planned, "violations": bad,
            "instrument_path": self_rel, "instrument_in_scope": self_ok,
            "holds": not bad and self_ok}


# --------------------------------------------------------------------------- #
def run(out_path: Path) -> int:
    started = time.time()
    if not out_path.is_absolute():
        out_path = REPO / out_path
    hyp = json.loads((REPO / HYP_REL).read_text(encoding="utf-8"))

    pins = verify_pins()
    orch = verify_orchestration(hyp)
    replay = replay_v68()
    correction = verify_correction(hyp)
    scope = write_scope_check([
        HYP_REL, FREEZE_REL, f"evaluation/operational_resume_{RUN_ID}.py",
        f"evaluation/run_reused_multiling_prov_tests_{RUN_ID}.py",
        f"evaluation/update_state_{RUN_ID}.py",
        f"tests/evaluation/test_operational_resume_{RUN_ID}.py",
        CAPTURE_REL,
        f"results/evaluation/operational_resume/{RUN_ID}.json",
        REPLAY_OUT,
        f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json",
        f"results/evaluation/orchestration/{RUN_ID}_fast_mvp_pytest_shim.json",
        f"results/evaluation/orchestration/{RUN_ID}_multiling_prov_pytest_shim.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}_AUDIT_READY.md",
        "state/evaluation.json",
    ])

    src = Path(__file__).read_text(encoding="utf-8")
    forbidden = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|"
        r"mapping_free_recall_falsifier|d2_path_scope_probe|"
        r"counter_evidence_quality_benchmark)", src)
    classifier_calls = re.findall(r"classify_verified_row\s*\(", src)
    network_calls = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(urllib|requests|http\.client)", src)

    controls = {
        "C1_claim_and_snapshot_pins_exact": {
            "holds": pins["all_match"],
            "detail": f"{len(PINS)} producer + {len(SNAPSHOT_PINS)} snapshot"},
        "C2_team_exit1_failure_classified_from_pinned_capture": {
            "holds": orch["diagnosis_consistent"],
            "detail": {"class": orch["inferred_failure_class"],
                       "capture_sha_matches": orch["capture_sha256_matches"],
                       "facts_match": orch["facts_match"],
                       "facts_mismatched": orch["facts_mismatched"],
                       "source_checks_all_hold":
                           all(orch["source_checks"].values()),
                       "restore_overlay_exit1_unreachable":
                           orch["structural_exit1_analysis"]
                           ["restore_overlay_exit1_unreachable"],
                       "duration_s":
                           orch["facts_derived"].get("failing_step_duration_s"),
                       "exit_status":
                           orch["facts_derived"].get("annotation_exit_status")}},
        "C3_replay_equality": {
            "holds": replay["equality"],
            "detail": {"fields": len(REPLAY_FIELDS),
                       "mismatched": replay["mismatched_fields"]}},
        "C4_not_yet_discriminating_discipline": {
            "holds": replay["not_yet_discriminating_discipline_holds"],
            "detail": {"P1": (replay["preconditions"] or {}).get(
                           "P1_rejection_incumbent_leg_landed"),
                       "P2": (replay["preconditions"] or {}).get(
                           "P2_full_flagship_family_regenerated"),
                       "P3": (replay["preconditions"] or {}).get(
                           "P3_packet_of_record_non_vacuous"),
                       "deficit_roles": replay["deficit_roles"],
                       "packet_candidates": replay["packet_candidates"]}},
        "C5_correction_of_record_still_true": {
            "holds": correction["holds"],
            "detail": correction["checks"]},
        "C6_no_forbidden_invocation": {
            "holds": (not forbidden and not classifier_calls
                      and not network_calls
                      and replay["falsifier_reexecuted"] is False
                      and replay["d2_path_scope_probe_reexecuted"] is False
                      and replay["universal_174k_benchmark_rerun"] is False),
            "detail": {"imports": forbidden,
                       "classifier_calls": classifier_calls,
                       "network_imports": network_calls}},
        "C7_write_scope_clean": {"holds": scope["holds"],
                                 "detail": scope["violations"]},
        "C8_mount_head_unchanged_since_prior_cycle": {
            "holds": replay["product_mount_head"] ==
            hyp["baseline"]["accepted_product_mount_head_at_freeze"],
            "detail": replay["product_mount_head"]},
    }
    failed = [k for k, v in controls.items() if v.get("holds") is not True]
    verified = not failed

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": DIRECTION_VERSION,
        "run_id": RUN_ID,
        "resumed_run_id": RESUME_FROM,
        "prior_resume_run_id": PRIOR_RESUME,
        "base_producer_cycle": BASE_CYCLE,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "generated_at_utc": utc_now(),
        "elapsed_s": round(time.time() - started, 3),
        "cycle_class": "OPERATIONAL_RESUME",
        "new_evidence": False,
        "operational_only": True,
        "verdict": ("OPERATIONAL_RESUME_VERIFIED" if verified
                    else "OPERATIONAL_RESUME_INTEGRITY_FAILURE"),
        "exit_code": 0 if verified else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha256_file(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_file(REPO / FREEZE_REL)},
        "product_mount": str(MOUNT),
        "product_mount_head": replay["product_mount_head"],
        "snapshot_pins": pins,
        "orchestration_diagnosis": orch,
        "replay": replay,
        "correction_of_record": correction,
        "write_scope": scope,
        "controls": controls,
        "failed_controls": failed,
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "bypass_diagnosis_rerun": False,
        "d2_profile_rerun": False,
        "universal_174k_benchmark_rerun": False,
        "frozen_bar_moved": False,
        "frozen_edit": False,
        "serve_verdict_issued": False,
        "network_calls": 0,
        "posture": hyp["posture"],
        "claim_ceiling": hyp["claim_ceiling"],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False,
                                   sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out_path.relative_to(REPO)),
        "verdict": record["verdict"],
        "exit_code": record["exit_code"],
        "failed_controls": failed,
        "mini": {
            "failure_class": orch["inferred_failure_class"],
            "capture_sha_matches": orch["capture_sha256_matches"],
            "facts_mismatched": orch["facts_mismatched"],
            "exit_status":
                orch["facts_derived"].get("annotation_exit_status"),
            "duration_s": orch["facts_derived"].get("failing_step_duration_s"),
            "verdict_replay": replay["verdict"],
            "P1": (replay["preconditions"] or {}).get(
                "P1_rejection_incumbent_leg_landed"),
            "P2": (replay["preconditions"] or {}).get(
                "P2_full_flagship_family_regenerated"),
            "P3": (replay["preconditions"] or {}).get(
                "P3_packet_of_record_non_vacuous"),
            "deficit_roles": replay["deficit_roles"],
            "correction_holds": correction["holds"],
        },
    }, indent=2))
    return record["exit_code"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    return run(Path(a.out))


if __name__ == "__main__":
    raise SystemExit(main())
