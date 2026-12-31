#!/usr/bin/env python3
"""Classify why a core-lane run stopped before an independent audit gate.

Why this exists
---------------
The product cycle is routinely resumed with the instruction "diagnose the
orchestration/validation failure".  From the producer tree alone the important
facts are: did the team job persist its snapshot, did the provider/agent step
fail, and did an independent gate ever get written?  This module answers those
questions from a committed GitHub Actions run/jobs snapshot -- no token, no job
logs, no guessing at a cause it cannot observe.

It deliberately does NOT:
* claim a provider/auth/quantum mechanism when the log is unavailable;
* treat a failed audit *or team* job as a product defect or as a verdict;
* write ``results/audit/**`` (only the independent auditor may write there).

Wrapper-contract inference (added by product cycle 52885395937)
---------------------------------------------------------------
Job logs stay 403, so the *cause* of an agent-step failure remains
unobserved.  What IS observable is the control-plane wrapper that ran the
agent, ``.github/scripts/run-ox-with-retry.sh``, because it is a file in
this repository.  Reading it (read-only, never editing ``.github/**``) turns
"we know nothing" into two narrower, checkable facts:

* ``transient_retry_within_step`` -- the wrapper always sleeps
  ``RETRY_DELAY`` (default 90 s) before a sleep-based transient retry, so a
  failed step shorter than that delay provably never took one.  The attempt
  *count* is never inferred, because model-rotation retries are unslept;
* ``failure_signature`` -- after a non-zero rc the wrapper tests its auth
  signature first (exit 76), then its transient signature (exit 75), and only
  otherwise prints ``OpenCode failed without transient/auth signature`` and
  exits with the agent's own rc.  Exit code 1 therefore means the FINAL
  attempt's log matched neither signature class, while a wrapper-defined exit
  code (64/65/66/67/70/75/76/77/78) is mapped to the meaning the wrapper
  source itself gives it -- but only when that literal is present in the
  source that was read.

Both fields are labelled ``inference``, pin the wrapper source they were
derived from (path, git ref, sha256) and never upgrade ``mechanism.status``
above ``UNOBSERVED``: no provider, auth, token or model cause is asserted.

The ``team`` block reports the persist step's OWN conclusion.  This matters
because the workflow guards that step with ``if: always()``: a failed producer
still publishes its (possibly unchanged) tree to the team ref, so "team job
failed" must never be reported as "no snapshot exists".  Whether that snapshot
carries a durable delta is a separate, git-ref fact and is deliberately not
inferred here.

Usage
-----
    python3 product/audit_step_diagnosis.py --raw <snapshot.json> --out <file.json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "product-audit-step-diagnosis/1"
TEAM_JOB = "team"
AUDIT_JOB = "audit"
AUDIT_STEP = "Independent audit"
QUANTUM_RE = re.compile(r"LEX_WORK_QUANTUM_EXPIRED\s+seconds=(\d+)")
EXIT_CODE_RE = re.compile(r"exit code\s+(\d+)", re.IGNORECASE)

#: Control-plane wrapper that actually launches every agent step.  READ-ONLY:
#: ``.github/**`` is control-plane scope and is never edited from this lane.
WRAPPER_PATH = ".github/scripts/run-ox-with-retry.sh"

#: Exit codes the wrapper defines for itself.  ``marker`` must literally occur
#: in the wrapper source before the meaning is asserted for that code, so a
#: wrapper revision that drops a code reports ``verified_in_source: false``
#: instead of publishing a stale mapping.
EXIT_CODE_MARKERS: dict[int, dict] = {
    64: {"meaning": "agent registry/card missing (validate_registry)",
         "marker": "return 64"},
    65: {"meaning": "requested agent card is LEGACY_DISABLED",
         "marker": "return 65"},
    66: {"meaning": "agent registry validation failed (validate_registry)",
         "marker": "return 66"},
    70: {"meaning": "working directory unavailable to run_once",
         "marker": "return 70"},
    67: {"meaning": "LEX_ZERO_DELTA_REPAIR (repair round produced nothing)",
         "marker": "exit 67"},
    75: {"meaning": "LEX_NETWORK_STALL / transient retries exhausted",
         "marker": "exit 75"},
    76: {"meaning": ("LEX_NO_HEALTHY_FREE_TOOL_MODEL, LEX_MODEL_HEALTH_MISSING "
                      "or LEX_MODEL_AUTH_POOL_EXHAUSTED"),
         "marker": "return 76"},
    77: {"meaning": "LEX_MODEL_ARGUMENT_MISSING",
         "marker": "return 77"},
    78: {"meaning": "LEX_WORK_QUANTUM_EXPIRED (agent work quantum)",
         "marker": "exit 78"},
}

#: The wrapper's own words for the branch that exits with the agent's rc when
#: the log carries neither an auth nor a transient signature.  Two revisions
#: exist (main's newer wording and the older lab wording); whichever is found
#: in the source read is reported, and neither is assumed.
NON_TRANSIENT_BRANCH_CANDIDATES = (
    "OpenCode failed without transient/auth signature",
    "OpenCode failed without transient signature",
)
#: Literals that mark the two signature classes the wrapper DOES detect.
AUTH_BRANCH_MARKER = "LEX_MODEL_AUTH_POOL_EXHAUSTED"
NETWORK_BRANCH_MARKER = "exit 75"

_RETRY_DELAY_RE = re.compile(r"OX_RETRY_DELAY_SECONDS:-(\d+)")
_MAX_ATTEMPTS_RE = re.compile(r"OX_MAX_ATTEMPTS:-(\d+)")

#: A transient retry always sleeps ``RETRY_DELAY`` first (main wrapper,
#: "rotating healthy free model pool before retry"; lab wrapper, "retrying"),
#: so a failed step shorter than that delay PROVABLY never took a
#: sleep-based transient retry.  Model-rotation retries are unslept, so the
#: ATTEMPT COUNT is deliberately never inferred from timing alone.
TRANSIENT_RETRY_SLEEP_REQUIRED = True


def wrapper_contract(root: Path | None = None) -> dict:
    """Read the retry wrapper's contract (read-only) and pin its bytes.

    The wrapper re-executes ``origin/main``'s own copy of itself whenever the
    checked-out copy differs, so ``origin/main`` is preferred: that is the
    version an audit job actually runs (the checked-out lab copy differs from
    main's by 183 lines as of this cycle).  A missing ref or file degrades to
    ``WRAPPER_UNAVAILABLE`` rather than to a guessed retry delay.
    """
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    text: str | None = None
    read_from: str | None = None
    try:
        proc = subprocess.run(
            ["git", "show", f"origin/main:{WRAPPER_PATH}"],
            cwd=str(root), capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0 and proc.stdout:
            text, read_from = proc.stdout, f"origin/main:{WRAPPER_PATH}"
    except Exception:                                    # noqa: BLE001
        text = None
    if text is None:
        candidate = root / WRAPPER_PATH
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8")
            read_from = f"worktree:{WRAPPER_PATH}"
    if text is None:
        return {"status": "WRAPPER_UNAVAILABLE", "path": WRAPPER_PATH}

    delay = _RETRY_DELAY_RE.search(text)
    attempts = _MAX_ATTEMPTS_RE.search(text)
    non_transient = next(
        (lit for lit in NON_TRANSIENT_BRANCH_CANDIDATES if lit in text), None
    )
    return {
        "status": "OK",
        "path": WRAPPER_PATH,
        "read_from": read_from,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "retry_delay_seconds": int(delay.group(1)) if delay else None,
        "max_attempts": int(attempts.group(1)) if attempts else None,
        "non_transient_exit_branch_literal": non_transient,
        "auth_branch_present": AUTH_BRANCH_MARKER in text,
        "network_branch_present": NETWORK_BRANCH_MARKER in text,
        # `restore_overlay || exit 1` after a zero rc is the wrapper's only
        # other route to exit 1; the function ends with an assignment, so it
        # cannot fail in the source read.  Recorded so the exit-1 attribution
        # below is auditable rather than assumed.
        "restore_overlay_ends_with_assignment": bool(
            re.search(r"OVERLAY=false\s*\n\}", text)
        ),
        "exit_code_markers": {
            str(code): {
                "meaning": spec["meaning"],
                "verified_in_source": spec["marker"] in text,
            }
            for code, spec in EXIT_CODE_MARKERS.items()
        },
    }


def wrapper_inference(contract: dict, step_seconds: float | None,
                      exit_code: int | None) -> dict:
    """Narrow, labelled inference from the wrapper contract + observed timing.

    Never raises ``mechanism.status`` above ``UNOBSERVED``: this says which
    branch of the wrapper the failure took, not why the agent failed.
    """
    out: dict = {
        "wrapper_contract": contract,
        "transient_retry_within_step": "UNKNOWN",
        "attempt_count": "NOT_OBSERVABLE_FROM_PUBLIC_DATA",
        "failure_signature": "UNKNOWN",
        "inference": True,
    }
    if contract.get("status") != "OK":
        out["basis"] = (
            "wrapper source unavailable, so no retry or exit-code contract "
            "could be read; no inference is made"
        )
        return out

    delay = contract.get("retry_delay_seconds")
    if step_seconds is not None and delay:
        # A sleep-based transient retry costs at least `delay` seconds, so a
        # failed step shorter than that delay cannot have taken one.  Rotation
        # retries sleep nothing, so they stay excluded from any count.
        out["transient_retry_within_step"] = (
            "IMPOSSIBLE_STEP_SHORTER_THAN_RETRY_DELAY"
            if TRANSIENT_RETRY_SLEEP_REQUIRED and step_seconds < delay
            else "POSSIBLE_STEP_NOT_SHORTER_THAN_RETRY_DELAY"
        )
        out["retry_delay_seconds"] = delay
        out["step_seconds"] = step_seconds

    markers = contract.get("exit_code_markers") or {}
    marker = markers.get(str(exit_code)) if exit_code is not None else None
    if marker is not None:
        out["exit_code_meaning"] = marker["meaning"]
        out["exit_code_meaning_verified_in_source"] = marker["verified_in_source"]

    branch = contract.get("non_transient_exit_branch_literal")
    if exit_code == 1 and branch:
        out["failure_signature"] = "FINAL_ATTEMPT_NO_AUTH_NO_TRANSIENT_SIGNATURE"
        out["basis"] = (
            "inference from the wrapper source that was read: after a "
            "non-zero rc the wrapper first tests its auth signature "
            f"({AUTH_BRANCH_MARKER!r} path -> exit 76) and then its transient "
            f"signature ({NETWORK_BRANCH_MARKER} path -> exit 75), and only "
            f"otherwise prints {branch!r} and exits with the agent's own rc. "
            "Exit 1 therefore means the FINAL attempt's log matched neither "
            "signature class; an earlier attempt may still have rotated on an "
            "auth signature, because rotation retries are unslept. The "
            "underlying cause (provider, token, model, agent config, prompt) "
            "stays UNOBSERVED because the job logs are HTTP 403"
        )
    elif exit_code is not None and marker is not None and marker["verified_in_source"]:
        out["failure_signature"] = f"WRAPPER_DEFINED_EXIT_{exit_code}"
        out["basis"] = (
            "inference from the wrapper source: the exit code is one the "
            "wrapper defines for itself and the defining literal was found in "
            "the source that was read"
        )
    else:
        out["basis"] = (
            "no wrapper branch matches this exit code/timing combination, so "
            "no signature is claimed"
        )
    return out


def _step(job: dict, name: str) -> dict | None:
    return next((s for s in job.get("steps") or [] if s.get("name") == name), None)


def _seconds_between(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return round((datetime.strptime(end, fmt) - datetime.strptime(start, fmt))
                 .total_seconds(), 1)


def _job_annotations(snapshot: dict, job: dict) -> list[dict]:
    """Return the check-run annotations for ``job`` from a committed snapshot.

    Two layouts are accepted because the raw snapshots were captured by hand:
    ``snapshot["annotations"][<job id>]`` (what the workflow-adjacent fetcher
    writes) and a job-local ``job["annotations"]`` list.  Anything else is
    treated as "not captured", never guessed.
    """
    ann = snapshot.get("annotations")
    if isinstance(ann, dict):
        for key in (str(job.get("id")), job.get("id")):
            if key in ann and isinstance(ann[key], list):
                return ann[key]
    job_ann = job.get("annotations")
    if isinstance(job_ann, list):
        return job_ann
    return []


def _failure_annotations(snapshot: dict, team: dict, audit: dict,
                         audit_step_failed: bool, failed_team_step: dict | None
                         ) -> dict:
    """Extract the *observable* failure annotations, if the snapshot has them.

    GitHub check-run annotations are public even when job logs require admin
    rights.  The workflow's own 45-minute agent wrapper announces
    ``LEX_WORK_QUANTUM_EXPIRED seconds=2700`` and exit code 78, so a quantum
    expiry can be stated as observed evidence instead of "mechanism unknown".
    """
    if audit_step_failed:
        job_name, job = AUDIT_JOB, audit
    elif failed_team_step is not None:
        job_name, job = TEAM_JOB, team
    else:
        job_name, job = None, {}
    messages = [
        str(a.get("message") or "")
        for a in _job_annotations(snapshot, job)
        if isinstance(a, dict)
    ]
    quantum_seconds = None
    exit_code = None
    quantum_message = None
    for message in messages:
        m = QUANTUM_RE.search(message)
        if m:
            quantum_seconds = int(m.group(1))
            quantum_message = message.strip()
        e = EXIT_CODE_RE.search(message)
        if e and exit_code is None:
            exit_code = int(e.group(1))
    return {
        "source": (
            "github_actions_check_run_annotations" if messages else "none"
        ),
        "annotations_available": bool(messages),
        "job": job_name,
        "exit_code": exit_code,
        "quantum_expired": quantum_seconds is not None,
        "quantum_seconds": quantum_seconds,
        "quantum_message": quantum_message,
        "messages": messages,
    }


def classify(snapshot: dict, *, wrapper_inference_enabled: bool = False) -> dict:
    """Pure classification of a committed run/jobs snapshot.

    ``wrapper_inference_enabled`` adds the labelled wrapper-contract block
    (see the module docstring); it defaults to ``False`` so that every
    artifact committed before this cycle still re-derives byte-identically
    from its raw snapshot.
    """
    run = snapshot.get("run") or {}
    jobs = {j.get("name"): j for j in snapshot.get("jobs") or []}
    team = jobs.get(TEAM_JOB) or {}
    audit = jobs.get(AUDIT_JOB) or {}
    audit_step = _step(audit, AUDIT_STEP)
    gate_step = _step(audit, "Enforce audit scope and read gate")
    persist_step = _step(audit, "Persist audit snapshot")
    validate_step = _step(team, "Validate active MVP producer state")
    scope_step = _step(team, "Enforce lane write scope")
    snapshot_step = _step(team, "Persist team snapshot")
    integrate = jobs.get("integrate") or {}

    team_ok = team.get("conclusion") == "success"
    audit_failed = audit.get("conclusion") == "failure"
    audit_step_failed = bool(audit_step and audit_step.get("conclusion") == "failure")
    gate_skipped = bool(gate_step and gate_step.get("conclusion") == "skipped")
    # The workflow guards "Persist team snapshot" with `if: always()`, so the
    # step conclusion is the FACT about the snapshot, independent of whether
    # the team job succeeded.  Reporting it as `team_ok and persist_ok` hides
    # the always-publish behaviour that lets a failed producer's (empty) tree
    # reach the team ref anyway.
    team_snapshot_persisted = bool(
        snapshot_step and snapshot_step.get("conclusion") == "success"
    )
    failed_team_step = next(
        (s for s in team.get("steps") or [] if s.get("conclusion") == "failure"),
        None,
    )
    audit_skipped = audit.get("conclusion") == "skipped"
    annotations = _failure_annotations(
        snapshot, team, audit, audit_step_failed, failed_team_step
    )
    quantum_seconds = annotations.get("quantum_seconds")
    quantum_expired = bool(annotations.get("quantum_expired"))
    # HTTP 200 on the run-jobs logs endpoint means the producing cycle (or a
    # later resume holding the producer token) actually downloaded the job
    # logs; "not downloadable" is then a false sentence, see the branch below.
    logs_available = bool(snapshot.get("logs_endpoint_status") == 200)

    if not team_ok and failed_team_step and audit_skipped:
        if failed_team_step.get("name") == "Run lane cycle":
            classification = "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
        else:
            classification = "TEAM_JOB_FAILED_OTHER_STEP"
    elif team_ok and audit_failed and audit_step_failed and gate_skipped:
        classification = "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    elif team_ok and audit_failed:
        classification = "AUDIT_JOB_FAILED_OTHER_STEP"
    elif team_ok and audit.get("conclusion") == "success":
        classification = "AUDIT_JOB_COMPLETED"
    else:
        classification = "TEAM_JOB_DID_NOT_COMPLETE_SUCCESSFULLY"

    audit_step_seconds = _seconds_between(
        (audit_step or {}).get("started_at"),
        (audit_step or {}).get("completed_at"),
    )
    failed_team_step_seconds = _seconds_between(
        (failed_team_step or {}).get("started_at"),
        (failed_team_step or {}).get("completed_at"),
    )
    if quantum_expired:
        who = ("the independent-audit agent" if failed_team_step is None
               else "the lane-cycle (producer) agent")
        mechanism_status = "OBSERVED_QUANTUM_EXPIRED"
        mechanism_claim = (
            "The agent was stopped by the workflow's own work quantum: the "
            f"public check-run annotation reads "
            f"{annotations.get('quantum_message')!r}"
            + (f" with exit code {annotations.get('exit_code')}"
               if annotations.get("exit_code") is not None else "")
            + f" after {audit_step_seconds or failed_team_step_seconds} s. "
            + (
                "No gate was written because the quantum ended before the "
                "agent could write one."
                if failed_team_step is None
                else "The producer was stopped before the workflow's state "
                     "validation and write-scope steps could run, so those "
                     "steps report 'skipped'; the always-run persist step "
                     "then published the tree it had."
            )
            + " No provider or auth cause is claimed."
        )
    elif not team_ok:
        # The mechanism block's vocabulary used to be binary: observed quantum
        # expiry, or UNOBSERVED with a claim that "job logs are not
        # downloadable without admin rights".  Producer cycles 40263308953 and
        # 40263483436 falsified the second half: with the producer token the
        # logs endpoint answers HTTP 200 and the cause is readable (model
        # gateway rejected the request parameter ``permissions``).  When the
        # snapshot records that the logs WERE fetched, claiming "not
        # downloadable" would publish a false sentence, and the status says so
        # honestly: the orchestration facts are observed, no quantum expiry
        # occurred, and the log-level cause belongs to the committed
        # lane-cycle log-evidence artifact (product/lane_cycle_log_evidence.py)
        # rather than to this instrument.
        mechanism_status = ("OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
                            if logs_available else "UNOBSERVED")
        if logs_available:
            mechanism_claim = (
                "The lane-cycle agent process exited non-zero after "
                f"{(failed_team_step or {}).get('started_at')} and before "
                f"{(failed_team_step or {}).get('completed_at')}. The "
                "workflow's 'Persist team snapshot' step is guarded by "
                "`if: always()` and concluded "
                f"{(snapshot_step or {}).get('conclusion')!r}, so the team "
                "ref can be published with ZERO durable delta. The job logs "
                "WERE downloadable in the producing cycle (HTTP "
                f"{snapshot.get('logs_endpoint_status')}) and are committed "
                "beside this diagnosis, so the log-level cause is observable "
                "and is classified by the lane-cycle log-evidence artifact "
                "built with product/lane_cycle_log_evidence.py. This "
                "instrument reports only the orchestration facts (step "
                "conclusions, durations) and observed no work-quantum expiry "
                "(quantum_expired=false); no provider, auth or token cause "
                "is asserted here."
            )
        else:
            mechanism_claim = (
                "The lane-cycle agent process exited non-zero after "
                f"{(failed_team_step or {}).get('started_at')} and before "
                f"{(failed_team_step or {}).get('completed_at')}. The "
                "workflow's 'Persist team snapshot' step is guarded by "
                "`if: always()` and concluded "
                f"{(snapshot_step or {}).get('conclusion')!r}, so the team "
                "ref can be published with ZERO durable delta. Job logs are "
                "not downloadable without admin rights, so no provider, "
                "auth, timeout or token mechanism is claimed."
            )
    else:
        mechanism_status = ("OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
                            if logs_available else "UNOBSERVED")
        mechanism_claim = (
            "The independent-audit agent process exited non-zero after "
            f"{(audit_step or {}).get('started_at')} and before "
            f"{(audit_step or {}).get('completed_at')}. "
            + (
                f"Job logs were downloadable (HTTP "
                f"{snapshot.get('logs_endpoint_status')}) and are committed "
                "beside this diagnosis; the log-level cause is classified by "
                "the lane-cycle log-evidence artifact."
                if logs_available else
                "Job logs are not downloadable without admin rights, so no "
                "provider, auth, timeout or token mechanism is claimed."
            )
        )

    if quantum_expired:
        # Name the agent that actually hit the quantum.  Both jobs run the
        # same 2700 s wrapper, so attributing a *team*-job expiry to "the
        # independent-audit agent" would be a false attribution of the kind
        # requirement 33 forbids; the failed job is observable from the
        # snapshot and is stated instead.  The audit-job wording is kept
        # byte-identical to the artifacts already committed for run
        # 40196023042 so a re-classification of that snapshot still compares
        # equal to its evidence of record.
        if failed_team_step is None:
            control_plane_attention = (
                "the independent-audit agent consumed the entire agent work "
                f"quantum ({quantum_seconds} s) before writing a gate. This is "
                "a control-plane budget/turnaround fact, not a product defect; "
                "a bounded audit-readiness dossier is published so the next "
                "audit does not have to re-derive the slice. .github/** is "
                "control-plane scope and is recorded, never edited from a lane."
            )
        else:
            control_plane_attention = (
                "the lane-cycle (producer) agent consumed the entire agent "
                f"work quantum ({quantum_seconds} s) before its cycle could "
                "finish, so the workflow's state-validation and write-scope "
                "steps were skipped and the always-run persist step published "
                "the tree it had. This is a control-plane budget/turnaround "
                "fact, not a product defect; a bounded audit-readiness dossier "
                "is published so the next audit does not have to re-derive the "
                "slice. .github/** is control-plane scope and is recorded, "
                "never edited from a lane."
            )
        next_action = (
            "Resume from the persisted team snapshot, consume the bounded "
            "audit-readiness dossier, and re-run the independent audit; do not "
            "infer a REVISE, BLOCKED verdict or a product regression from a "
            "quantum expiry."
        )
    elif team_ok:
        control_plane_attention = (
            "re-run the independent audit; no workflow change is identified "
            "from the observable snapshot"
        )
        next_action = (
            "Resume from the persisted team snapshot, re-verify the lane "
            "deliverable and make the snapshot audit-ready; do not infer a "
            "REVISE, a BLOCKED verdict or a product regression from a failed "
            "audit job."
        )
    else:
        control_plane_attention = (
            "resume from the persisted snapshot and verify whether it "
            "carries a durable delta; `if: always()` can publish a "
            "failed producer's unchanged tree, which the producer-side "
            "scope and validation steps never get to reject"
        )
        next_action = (
            "Resume from the persisted team snapshot, prove whether it "
            "has a durable delta against its predecessor, re-verify the "
            "lane deliverable and make the snapshot audit-ready; do not "
            "infer a REVISE, a BLOCKED verdict or a product regression "
            "from a failed producer step."
        )

    # Wrapper-contract inference (read-only; .github/** is never edited).
    # Opt-in so that every artifact committed before this cycle still
    # re-derives byte-identically from its raw snapshot (the historical
    # cycle tests compare whole records); this cycle's artifacts are produced
    # with `--wrapper-inference`.
    wrapper_block = None
    if wrapper_inference_enabled:
        # `failed_team_step is None` means the producer succeeded, so the
        # agent step that failed is the audit step; otherwise the lane cycle.
        agent_step_seconds = (failed_team_step_seconds
                              if failed_team_step is not None
                              else audit_step_seconds)
        wrapper_block = wrapper_inference(
            wrapper_contract(), agent_step_seconds, annotations.get("exit_code")
        )

    mechanism_rec: dict = {
        "status": mechanism_status,
        "logs_available": bool(snapshot.get("logs_endpoint_status") == 200),
        "logs_endpoint_status": snapshot.get("logs_endpoint_status"),
        "annotations_available": annotations.get("annotations_available"),
        "quantum_expired": quantum_expired,
        "quantum_seconds": quantum_seconds,
        "exit_code": annotations.get("exit_code"),
        "claim": mechanism_claim,
    }
    if wrapper_block is not None:
        # Narrow, labelled inference from the control-plane wrapper's own
        # source + the observed step duration.  It never raises `status`
        # above UNOBSERVED and never names a provider/auth cause.
        mechanism_rec["wrapper_inference"] = wrapper_block

    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "run_id": str(run.get("id")),
        "run_name": run.get("name"),
        "run_conclusion": run.get("conclusion"),
        "classification": classification,
        "team": {
            "conclusion": team.get("conclusion"),
            "team_snapshot_persisted": team_snapshot_persisted,
            "team_snapshot_step_conclusion": (snapshot_step or {}).get(
                "conclusion"
            ),
            "team_snapshot_persisted_after_failed_team_job": bool(
                not team_ok and team_snapshot_persisted
            ),
            "failed_step": (failed_team_step or {}).get("name"),
            "failed_step_seconds": _seconds_between(
                (failed_team_step or {}).get("started_at"),
                (failed_team_step or {}).get("completed_at"),
            ),
            "producer_state_validation_ran": bool(
                validate_step and validate_step.get("conclusion") == "success"
            ),
            "producer_state_validation_step_conclusion": (validate_step or {}).get(
                "conclusion"
            ),
            "write_scope_step_ran": bool(
                scope_step and scope_step.get("conclusion") == "success"
            ),
            "write_scope_step_conclusion": (scope_step or {}).get("conclusion"),
        },
        "audit": {
            "conclusion": audit.get("conclusion"),
            "failed_step": AUDIT_STEP if audit_step_failed else None,
            "independent_audit_step_seconds": audit_step_seconds,
            "gate_step": (gate_step or {}).get("conclusion"),
            "persist_step": (persist_step or {}).get("conclusion"),
            # Only a gate step that actually ran and succeeded can have
            # written a gate JSON.  A skipped audit job has no gate steps at
            # all, so "not skipped" is not evidence that a gate exists.
            "gate_file_written": bool(
                gate_step and gate_step.get("conclusion") == "success"
            ),
        },
        "integrate": {
            "conclusion": integrate.get("conclusion"),
            "why_skipped": (
                "audit job did not succeed, so the integrate job is skipped by "
                "the workflow condition"
                if integrate.get("conclusion") == "skipped" else None
            ),
        },
        "mechanism": mechanism_rec,
        "observed_failure": annotations,
        "adjudication": {
            "product_defect": False,
            "verdict_written": False,
            "team_work_preserved": team_snapshot_persisted,
            "requires_product_repair": False,
            "control_plane_attention": control_plane_attention,
            "next_action": next_action,
        },
        "claim_ceiling": (
            "This artifact classifies an orchestration failure from a public "
            "run/jobs snapshot. It asserts no cause it could not observe, writes "
            "no audit gate, treats no run as accepted or rejected, and makes no "
            "product, legal or serve claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, help="committed run/jobs snapshot")
    ap.add_argument("--out", required=True, help="output JSON path")
    ap.add_argument("--wrapper-inference", action="store_true",
                    help="add the labelled wrapper-contract inference block "
                         "(additive; leave off to reproduce pre-existing "
                         "artifacts byte-identically)")
    args = ap.parse_args(argv)
    snapshot = json.loads(Path(args.raw).read_text(encoding="utf-8"))
    rec = classify(snapshot,
                   wrapper_inference_enabled=args.wrapper_inference)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"out": str(out), "classification": rec["classification"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
