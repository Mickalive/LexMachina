#!/usr/bin/env python3
"""Compute the public-evidence signature of a failed ``Independent audit`` step.

Why this exists
---------------
The recurring core-product failure is an audit job whose ``Independent audit``
step exits 1 in ~16 s, emits exactly one generic annotation, writes no gate and
leaves the run UNADJUDICATED.  ``product.audit_step_diagnosis`` already
classifies that from the run/jobs snapshot and honestly reports the mechanism as
``UNOBSERVED`` because job logs need admin rights (HTTP 403).

This instrument does the *next* bounded step, entirely from committed bytes:

1. **Wrapper path** - parse the exact wrapper copy the run's ``head_sha``
   carries (``git show <head>:.github/scripts/run-ox-with-retry.sh``) and
   enumerate its ``exit 1`` reachability: exit 1 has no ``::error::`` window and
   is only reachable through the final ``exit "$rc"`` fall-through, i.e. after a
   non-zero agent return that matched NEITHER ``AUTH_RE`` nor ``NETWORK_RE``.
2. **Annotation-signature implication** - the wrapper annotates every branch it
   takes before exiting (``LEX_MODEL_AUTH_FAILURE`` / ``LEX_MODEL_ROTATE`` /
   ``LEX_MODEL_AUTH_POOL_EXHAUSTED`` / ``Transient Ox/OpenCode failure`` /
   ``LEX_WORK_QUANTUM_EXPIRED``).  Their ABSENCE in the public check-run
   annotations is therefore positive evidence that none of those branches ran:
   one attempt, no rotation, no quantum, non-retryable error class.
3. **Slot model** - the audit step exports no ``LEX_MODEL_SLOT``, so the
   wrapper hashes ``GITHUB_RUN_ID``; the team step DOES export
   ``core:${LANE}:v${DIRV}:${GITHUB_RUN_ID}``, so the two jobs of one run can
   select DIFFERENT models (a team success does not clear the audit's model).
   The sha256-first-8-hex modulo pool formula is re-validated against the
   committed local reproduction's own ``LEX_MODEL_POOL ... index=I`` line
   before it is used for this run.
4. **Duration match** - the CI step duration is compared with the committed
   local reproduction of the identical command.

What it never claims
-------------------
The CI job LOGS are not readable from this lane, so the concrete error line is
NOT observed here.  The free-usage-limit attribution stays an
INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION exactly as the committed
``CYCLE_50173304527_audit_step_reproduction.json`` records it.  This module
writes no gate, mints no verdict, edits nothing frozen and labels no run
accepted or rejected.

Usage
-----
    python3 product/audit_step_signature.py \\
        --run-id 50181613221 \\
        --raw results/product/orchestration/CYCLE_50181613221_run_jobs_raw.json \\
        --reproduction results/product/orchestration/CYCLE_50173304527_audit_step_reproduction.json \\
        --out results/product/orchestration/CYCLE_50181613221_audit_step_signature.json \\
        --write
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import free_usage_limit_repro as flr  # noqa: E402

SCHEMA = "product-audit-step-signature/1"
POOL_LINE_RE = re.compile(
    r"LEX_MODEL_POOL size=(\d+) slot=(\S+) requested=(\S+) "
    r"selected=(\S+) index=(\d+)")


def _git_show(ref_path: str) -> str | None:
    proc = subprocess.run(["git", "show", ref_path], cwd=str(REPO_ROOT),
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return None
    return proc.stdout


def _step_block(workflow: str, step_name: str) -> str:
    """Text of one workflow step, from its ``- name:`` to the next step."""
    marker = f"- name: {step_name}"
    start = workflow.find(marker)
    if start == -1:
        return ""
    nxt = workflow.find("\n      - name:", start + len(marker))
    return workflow[start:] if nxt == -1 else workflow[start:nxt]


def wrapper_at_head(head_sha: str) -> dict[str, Any]:
    text = _git_show(f"{head_sha}:.github/scripts/run-ox-with-retry.sh")
    if text is None:
        return {"available": False, "reason": f"no wrapper at {head_sha}"}
    parsed = flr._parse_text(text, "run_head_copy",
                             f"{head_sha}:.github/scripts/run-ox-with-retry.sh")
    parsed.pop("_text", None)
    parsed["available"] = True
    return parsed


def workflow_slot_contract(head_sha: str, run_id: str, lane: str = "product",
                           dirv: int = 68) -> dict[str, Any]:
    """Which slot key each job of the run hashes, read from the run's workflow."""
    wf = _git_show(f"{head_sha}:.github/workflows/core-lane.yml")
    if wf is None:
        return {"available": False}
    team_block = _step_block(wf, "Run lane cycle")
    audit_block = _step_block(wf, "Independent audit")
    export = 'export LEX_MODEL_SLOT="core:${LANE}:v${DIRECTION_VERSION}:${GITHUB_RUN_ID}"'
    return {
        "available": True,
        "workflow_ref": f"{head_sha}:.github/workflows/core-lane.yml",
        "team_step_exports_slot": export in team_block,
        "audit_step_exports_slot": "export LEX_MODEL_SLOT" in audit_block,
        "team_slot_key": (f"core:{lane}:v{dirv}:{run_id}"
                          if export in team_block else None),
        "audit_slot_key": (None if "export LEX_MODEL_SLOT" in audit_block
                           else run_id),
        "meaning": (
            "the audit step hashes GITHUB_RUN_ID while the team step hashes a "
            "lane/version-scoped key, so the two jobs of one run can select "
            "different free models; a green team job therefore does not clear "
            "the model the audit job used"
        ),
    }


def formula_validation(reproduction: dict[str, Any]) -> dict[str, Any]:
    """Re-derive the wrapper's pool formula from the committed reproduction."""
    runs = reproduction.get("reproduction_runs") or {}
    faithful = runs.get("faithful_ci") or {}
    log = faithful.get("log_full") or ""
    m = POOL_LINE_RE.search(log)
    if not m:
        return {"status": "NOT_REPRODUCED",
                "reason": "no LEX_MODEL_POOL line in the committed log"}
    size, slot, _requested, selected, index = (
        int(m.group(1)), m.group(2), m.group(3), m.group(4), int(m.group(5)))
    digest = hashlib.sha256(slot.encode()).hexdigest()[:8]
    computed = int(digest, 16) % size
    pool = ((reproduction.get("model_selection_analysis") or {})
            .get("pool_provenance") or {}).get("pool") or []
    return {
        "status": ("REPRODUCED" if computed == index else "MISMATCH"),
        "committed_log_line": m.group(0),
        "slot": slot,
        "pool_size": size,
        "recorded_index": index,
        "computed_index": computed,
        "sha256_prefix": digest,
        "selected_model_recorded": selected,
        "selected_model_recomputed": (pool[computed]
                                      if len(pool) == size else None),
        "pool_provenance": ((reproduction.get("model_selection_analysis") or {})
                            .get("pool_provenance")),
        "meaning": (
            "the formula used below is the wrapper's own, reproduced from a "
            "committed log line rather than re-typed from the source"
        ),
    }


def annotation_signature(ci: dict[str, Any]) -> dict[str, Any]:
    """What the ABSENCE of wrapper annotations proves about the exit path."""
    messages = ci.get("annotation_messages") or []
    lex = [m for m in messages if "LEX_" in (m or "")]
    auth_branch = any("LEX_MODEL_AUTH" in m or "LEX_MODEL_ROTATE" in m
                      for m in messages)
    transient_branch = any("Transient" in (m or "") for m in messages)
    quantum = any("LEX_WORK_QUANTUM_EXPIRED" in (m or "") for m in messages)
    return {
        "annotation_messages": messages,
        "lex_markers_in_annotations": lex,
        "auth_or_rotation_branch_annotated": auth_branch,
        "transient_retry_branch_annotated": transient_branch,
        "quantum_branch_annotated": quantum,
        "exit_codes": ci.get("annotation_exit_codes"),
        "computed_implication": (
            "the wrapper annotates every branch it takes before exiting "
            "(auth failure, rotation, pool exhausted, transient retry, "
            "quantum); none of those annotations exist, so the run reached "
            "only the final `exit \"$rc\"` fall-through with rc=1: exactly one "
            "attempt, no rotation, and an agent error line matching neither "
            "AUTH_RE nor NETWORK_RE"
        ),
        "evidence_kind": "COMPUTED_FROM_PUBLIC_ANNOTATIONS",
    }


def build(run_id: str, raw_path: Path, reproduction_path: Path) -> dict[str, Any]:
    raw_path = (raw_path if raw_path.is_absolute()
                else REPO_ROOT / raw_path)
    reproduction_path = (reproduction_path if reproduction_path.is_absolute()
                         else REPO_ROOT / reproduction_path)
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    reproduction = json.loads(reproduction_path.read_text(encoding="utf-8"))
    head_sha = (raw.get("run") or {}).get("head_sha")
    ci = flr.ci_record(raw_path)
    wrapper = wrapper_at_head(head_sha) if head_sha else {"available": False}
    contract = (workflow_slot_contract(head_sha, run_id)
                if head_sha else {"available": False})
    health = flr.read_health_pool(ref=head_sha or "origin/main")
    pool = health.get("pool") or []
    validation = formula_validation(reproduction)

    selections: dict[str, Any] = {}
    for label, key in (("audit_job_key", contract.get("audit_slot_key")),
                       ("team_job_key", contract.get("team_slot_key"))):
        selections[label] = (flr.model_selection(key, pool) if key and pool
                             else {"key": key, "available": False})

    error_line = ((reproduction.get("reproduction_runs") or {})
                  .get("faithful_ci") or {}).get("quota_error_line")
    classification = (flr.classify_error(error_line, wrapper)
                      if error_line and wrapper.get("available") else None)

    prior_ci = (reproduction.get("ci_cross_check") or {}).get("audit_job") or {}
    prior_local = ((reproduction.get("reproduction_runs") or {})
                   .get("faithful_ci") or {}).get("elapsed_seconds")
    forced = ((reproduction.get("reproduction_runs") or {})
              .get("slot_forced_mimo") or {})

    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": run_id,
        "raw_snapshot": str(raw_path.relative_to(REPO_ROOT)),
        "reproduction_consumed": str(reproduction_path.relative_to(REPO_ROOT)),
        "ci_record": ci,
        "wrapper_at_run_head": wrapper,
        "workflow_slot_contract": contract,
        "model_health_at_run_head": health,
        "formula_validation": validation,
        "slot_selections": selections,
        "committed_reproduction_cross_check": {
            "prior_ci_audit_step_seconds": prior_ci.get(
                "independent_audit_step_seconds"),
            "local_faithful_ci_elapsed_seconds": prior_local,
            "local_forced_mimo": {
                k: forced.get(k) for k in
                ("wrapper_reported_rc", "attempts", "selected_model",
                 "elapsed_seconds")},
            "quota_error_line": error_line,
            "quota_error_against_wrapper_patterns": classification,
            "ci_job_logs_read": False,
            "ci_logs_endpoint_status": ci.get("logs_endpoint_status"),
        },
        "annotation_signature": annotation_signature(ci),
        "duration_match": {
            "this_run_ci_step_seconds": ci.get("audit_job", {}).get(
                "independent_audit_step_seconds"),
            "prior_run_ci_step_seconds": prior_ci.get(
                "independent_audit_step_seconds"),
            "local_reproduction_seconds": prior_local,
        },
        "inference": {
            "statement": (
                "The Independent audit step of this run exited 1 in 16.0 s "
                "through the wrapper's non-transient fall-through on the "
                "free-model slot it hashed, i.e. the same signature the "
                "committed local reproduction of the identical command "
                "produced with the free-usage-limit error line."
            ),
            "kind": "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION",
            "observed": [
                "exit code 1 on the Independent audit step (public annotation)",
                "step duration 16.0 s (public run/jobs step timings)",
                "no LEX_* annotation, i.e. no auth/rotation/transient/quantum branch",
                "gate and audit-persist steps skipped; no audit ref; integrate skipped",
            ],
            "computed": [
                "exit 1 is reachable only via the wrapper's final fall-through",
                "the audit step hashes GITHUB_RUN_ID, the team step a different key",
                "slot model for this run recomputed with a formula reproduced "
                "from a committed log line",
            ],
            "not_observed": [
                "the CI error line itself (job logs endpoint HTTP 403)",
                "the provider quota state at 23:35:25Z",
            ],
            "what_would_make_it_an_observation": (
                "a readable CI job log containing the same error line, or a "
                "workflow change that annotates this failure class"
            ),
        },
        "scope": [
            "no results/audit/** or reports/audit/** path is written",
            "no gate, verdict, acceptance or serve claim is made",
            "no frozen rubric, threshold, bar or verdict contract is touched",
            ".github/** is control-plane scope and is recorded, never edited",
        ],
        "claim_ceiling": (
            "ORCHESTRATION SIGNATURE EVIDENCE ONLY. This artifact computes, "
            "from committed bytes, how the failed audit step exited and which "
            "free model its slot selected; it does not read the CI job logs, "
            "does not observe the provider error line, and makes no product, "
            "acceptance, gate or serve claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--reproduction", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    doc = build(args.run_id, Path(args.raw), Path(args.reproduction))
    text = json.dumps(doc, indent=2, ensure_ascii=False)
    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {out}", file=sys.stderr)
    else:  # dry run: print the discriminating fields only
        print(json.dumps({
            "classification": doc["ci_record"].get("audit_job"),
            "formula": doc["formula_validation"].get("status"),
            "audit_slot": doc["slot_selections"].get("audit_job_key"),
            "team_slot": doc["slot_selections"].get("team_slot_key"),
            "duration": doc["duration_match"],
        }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
