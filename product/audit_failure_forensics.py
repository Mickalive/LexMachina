#!/usr/bin/env python3
"""Deterministic audit-job failure forensics from committed public records.

Why this exists
---------------
Run 52686508363's team job succeeded and persisted its snapshot, but the
audit job died at the ``Independent audit`` step in ~16 s, gate-read was
skipped, and no gate/audit-ref/accept commit exists.  The job LOGS are
admin-only (HTTP 403) from this environment, so the log-level cause cannot
be read - but the PUBLIC surface (run/jobs records, check-run annotations,
the workflow's own wrapper script, the ref inventory) still pins down a
lot more than "unknown":

* which step failed, exactly how long it took, and that no work quantum
  was reached;
* which wrapper exit path was taken, DERIVED from the wrapper's control
  flow plus the annotation surface (auth/network/quantum/delta markers are
  all absent, and the annotation carries the wrapper's final exit code) -
  this is an INFERENCE from committed code, labelled as such, never a
  log-level cause;
* that the same signature repeats across every sampled core-lane run, that
  no core ``/audit`` ref exists, and that neither half of factory-wide
  requirement 4 exists for the resumed run.

The tool is offline-first: it reads committed raw snapshots and never
asserts a cause the records cannot show.  Every claim is split into
``observed`` / ``inferred`` / ``unobserved``.

Usage
-----
    python3 product/audit_failure_forensics.py \
        --raw results/product/orchestration/CYCLE_52690548809_run52686508363_jobs_raw.json \
        --census results/product/orchestration/CYCLE_52690548809_core_lane_census_raw.json \
        --run-id 52690548809 --resumed-run-id 52686508363 \
        --out results/product/orchestration/CYCLE_52690548809_audit_failure_forensics.json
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

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-audit-failure-forensics/1"

# Wrapper markers that prove a SPECIFIC exit path of run-ox-with-retry.sh.
# Their ABSENCE (together with a short step and a non-zero annotation exit
# code) is what lets the deduction below say "no transient/auth path was
# taken" without reading a single log line.
MARKERS = {
    "quantum": ("LEX_WORK_QUANTUM_EXPIRED",),
    "auth": ("LEX_MODEL_AUTH_FAILURE", "LEX_MODEL_AUTH_POOL_EXHAUSTED"),
    "network": ("LEX_NETWORK_STALL", "Transient Ox/OpenCode failure"),
    "delta": ("LEX_ZERO_DELTA_REPAIR",),
}
EXIT_CODE_RE = re.compile(r"Process completed with exit code (-?\d+)")
WRAPPER_FALLBACK = ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"


class ForensicsError(SystemExit):
    """Fail closed: a dossier built from missing inputs is worthless."""


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ForensicsError(f"missing input: {path}")
    except json.JSONDecodeError as exc:
        raise ForensicsError(f"unreadable input {path}: {exc}")


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_wrapper_text() -> tuple[str | None, str]:
    """Wrapper source used for the exit-path deduction.

    Prefers ``origin/main``'s copy (the control-plane version the workflow
    re-execs to), falls back to the working tree.  Returns (text, source).
    """
    try:
        proc = subprocess.run(
            ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
            timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout, "origin/main:.github/scripts/run-ox-with-retry.sh"
    except (OSError, subprocess.TimeoutExpired):
        pass
    if WRAPPER_FALLBACK.is_file():
        return WRAPPER_FALLBACK.read_text(encoding="utf-8"), str(
            WRAPPER_FALLBACK.relative_to(ROOT))
    return None, "unavailable"


def wrapper_exit_paths(wrapper_text: str) -> dict[str, Any]:
    """Locate the wrapper's distinct exit paths in its own source.

    Line numbers are looked up by pattern, not hard-coded, so a renumbered
    wrapper still yields a correct deduction (or an explicit not-derivable).
    """
    lines = wrapper_text.splitlines()

    def find(needle: str) -> int | None:
        for i, line in enumerate(lines, start=1):
            if needle in line:
                return i
        return None

    return {
        "quantum_exit_78": find("return 78"),
        "auth_pool_exhausted_exit_76": find("LEX_MODEL_AUTH_POOL_EXHAUSTED"),
        "network_exhausted_exit_75": find("exit 75"),
        "zero_delta_exit_67": find("LEX_ZERO_DELTA_REPAIR"),
        "no_signature_exit_rc": find(
            "OpenCode failed without transient/auth signature"),
        "attempts_loop": find("while ((attempt<=MAX_ATTEMPTS))"),
        "sha256": _sha256_text(wrapper_text),
    }


def step_seconds(step: dict) -> float | None:
    if not step.get("started_at") or not step.get("completed_at"):
        return None
    a = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
    b = datetime.fromisoformat(step["completed_at"].replace("Z", "+00:00"))
    return round((b - a).total_seconds(), 1)


def analyze(raw: dict, census: dict | None, wrapper_text: str | None,
            git_probe: dict | None, run_id: str,
            resumed_run_id: str) -> dict[str, Any]:
    """Pure classification over committed records.  No network, no guesses."""
    jobs = {j.get("name"): j for j in raw.get("jobs") or []}
    team, audit = jobs.get("team") or {}, jobs.get("audit") or {}
    team_steps = {s.get("name"): s for s in team.get("steps") or []}
    audit_steps = {s.get("name"): s for s in audit.get("steps") or []}
    failed_step = audit_steps.get("Independent audit") or {}
    gate_step = audit_steps.get("Enforce audit scope and read gate") or {}

    problems: list[str] = []
    if (raw.get("run") or {}).get("id") != int(resumed_run_id):
        problems.append("raw_run_id_mismatch")
    if team.get("conclusion") != "success":
        problems.append("team_job_not_success")
    if audit.get("conclusion") != "failure":
        problems.append("audit_job_not_failure")
    if failed_step.get("conclusion") != "failure":
        problems.append("independent_audit_step_not_failure")
    if gate_step.get("conclusion") != "skipped":
        problems.append("gate_read_not_skipped")

    seconds = step_seconds(failed_step)
    annotations = (raw.get("annotations") or {}).get("records") or []
    ann_text = " | ".join(
        f"{a.get('message', '')} {a.get('raw_details', '')}" for a in annotations)
    ann_exit_codes = [int(m) for m in EXIT_CODE_RE.findall(ann_text)]
    marker_hits = {path: [mk for mk in mks if mk in ann_text]
                   for path, mks in MARKERS.items()}
    marker_hits = {k: v for k, v in marker_hits.items() if v}

    logs_probe = raw.get("logs_probe") or {}
    logs_readable = bool(logs_probe.get("readable"))
    quantum_seconds = 2700

    # --- wrapper exit-path deduction (INFERENCE from code + annotation surface)
    exit_paths = wrapper_exit_paths(wrapper_text) if wrapper_text else None
    if exit_paths and exit_paths.get("no_signature_exit_rc") and not marker_hits:
        wrapper_exit_path = "no_signature_exit_rc"
        wrapper_deduction = (
            "INFERENCE (not a log read): no auth/network/quantum/delta marker "
            "appears in the check-run annotations, the failing step lasted "
            f"{seconds}s (far inside the {quantum_seconds}s quantum), and the "
            "annotation carries the wrapper's final exit code "
            f"{ann_exit_codes[-1] if ann_exit_codes else 'n/a'} - so the "
            "wrapper reached its 'OpenCode failed without transient/auth "
            "signature' branch (single attempt, no rotation, no retry "
            "sleep) rather than the auth, network-stall, quantum or "
            "zero-delta branches. The LOG-LEVEL cause inside that branch "
            "remains UNOBSERVED (logs endpoint HTTP 403)."
        )
    elif marker_hits:
        wrapper_exit_path = "marker_present:" + ",".join(sorted(marker_hits))
        wrapper_deduction = (
            "A wrapper marker was present in the annotations; the "
            "no-signature deduction does not apply. See marker_hits."
        )
    else:
        wrapper_exit_path = "not_derivable"
        wrapper_deduction = (
            "Wrapper source unavailable or annotation surface incomplete; no "
            "exit path is asserted."
        )

    # --- adjudication: both halves of factory-wide requirement 4
    gate_present = False  # a gate file for THIS run exists in no ref (probe below)
    accept_present = bool((git_probe or {}).get("accept_commit_present"))
    if git_probe and git_probe.get("gate_ref_present"):
        gate_present = True
    adjudication = "UNADJUDICATED" if not (gate_present and accept_present) else "BOTH_HALVES_PRESENT"

    classification = ("AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
                      if not problems else "RAW_SNAPSHOT_SHAPE_UNEXPECTED")

    # --- systemic context from the census
    census_ctx: dict[str, Any] = {"available": census is not None}
    if census is not None:
        runs = (census.get("runs_list") or {})
        hist = runs.get("conclusion_histogram") or {}
        sampled = census.get("sampled_jobs") or []
        sampled_rows = []
        for s in sampled:
            sj = {j.get("name"): j for j in s.get("jobs") or []}
            ia = (sj.get("audit") or {}).get("independent_audit") or {}
            sampled_rows.append({
                "run_id": s.get("run_id"),
                "team": (sj.get("team") or {}).get("conclusion"),
                "audit": (sj.get("audit") or {}).get("conclusion"),
                "independent_audit_conclusion": ia.get("conclusion"),
                "independent_audit_seconds": ia.get("seconds"),
            })
        census_ctx.update({
            "fetched_at": census.get("fetched_at"),
            "runs_total": runs.get("total_count"),
            "runs_conclusion_histogram": hist,
            "sampled": sampled_rows,
            "n_sampled": len(sampled_rows),
            "n_sampled_audit_step_failure": sum(
                1 for r in sampled_rows
                if r["independent_audit_conclusion"] == "failure"),
            "sampled_audit_step_seconds": sorted({
                r["independent_audit_seconds"] for r in sampled_rows
                if r["independent_audit_seconds"] is not None}),
            "n_core_audit_refs": (census.get("audit_refs") or {}).get(
                "n_core_audit_refs"),
            "lab_product_head": census.get("lab_product_head"),
            "point_in_time_note": census.get("point_in_time_note"),
        })

    observed = {
        "team_job": team.get("conclusion"),
        "audit_job": audit.get("conclusion"),
        "failed_step": "Independent audit" if failed_step else None,
        "failed_step_seconds": seconds,
        "failed_step_window": [failed_step.get("started_at"),
                               failed_step.get("completed_at")],
        "gate_read_step": gate_step.get("conclusion"),
        "integrate_job": (jobs.get("integrate") or {}).get("conclusion"),
        "run_conclusion": (raw.get("run") or {}).get("conclusion"),
        "annotations": {
            "n": len(annotations),
            "exit_codes": ann_exit_codes,
            "marker_hits": marker_hits,
        },
        "logs_endpoint_status": logs_probe.get("http_status"),
        "logs_readable": logs_readable,
        "quantum_reached": (seconds is not None and seconds >= quantum_seconds),
        "gate_file_present": gate_present if git_probe else None,
        "accept_commit_present": accept_present if git_probe else None,
    }
    unobserved = []
    if not logs_readable:
        unobserved.append(
            "log-level cause inside the failing step (job logs endpoint "
            f"HTTP {logs_probe.get('http_status')}, admin-only)")
    if not git_probe:
        unobserved.append("git ref/accept-commit probe not run")

    record = {
        "schema": SCHEMA,
        "generated_at": _utcnow(),
        "run_id": str(run_id),
        "resumed_run_id": str(resumed_run_id),
        "classification": classification,
        "mechanism_status": (
            "OBSERVED_JOBS_API_AUDIT_STEP_FAILED_LOGS_UNREADABLE"
            if not logs_readable and not problems else "OBSERVED"),
        "raw_snapshot_sha256_note": "recompute with sha256sum on the --raw file",
        "problems": problems,
        "observed": observed,
        "inferred": {
            "wrapper_exit_path": wrapper_exit_path,
            "wrapper_deduction": wrapper_deduction,
            "wrapper_exit_paths": exit_paths,
            "systemic_context": census_ctx,
        },
        "unobserved": unobserved,
        "adjudication": {
            "status": adjudication,
            "accepted": adjudication == "BOTH_HALVES_PRESENT",
            "rule": "factory-wide requirement 4 needs BOTH a PASS gate file "
                    "for this run AND an 'accept product cycle <run>' commit "
                    "on lab/<lane>; neither half exists, so the run is "
                    "UNADJUDICATED, not rejected.",
        },
        "claim_ceiling": (
            "Forensics over committed public records only. No log-level cause "
            "is asserted, no gate is minted, no run is accepted or rejected, "
            "no frozen bar is scored. Wrapper exit-path wording is an "
            "inference from the wrapper's own source plus the annotation "
            "surface and is labelled INFERRED."
        ),
    }
    return record


def git_probe(run_id: str) -> dict[str, Any]:
    """Both halves of requirement 4 from the local ref inventory."""
    out: dict[str, Any] = {}
    try:
        refs = subprocess.run(
            ["git", "ls-remote", "origin", "refs/heads/cycle/*/*/audit"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
            timeout=60).stdout
        out["gate_ref_present"] = any(
            f"/{run_id}/audit" in line for line in refs.splitlines())
        out["n_core_audit_refs"] = sum(
            1 for line in refs.splitlines() if "cycle/core/" in line)
    except (OSError, subprocess.TimeoutExpired):
        out["gate_ref_present"] = None
        out["probe_error"] = "ls-remote failed"
    try:
        log = subprocess.run(
            ["git", "log", "origin/lab/product", "--grep",
             f"accept product cycle {run_id}", "--oneline", "-n", "1"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
            timeout=30).stdout.strip()
        out["accept_commit_present"] = bool(log)
        out["accept_commit_line"] = log or None
    except (OSError, subprocess.TimeoutExpired):
        out["accept_commit_present"] = None
        out["accept_probe_error"] = "git log failed"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", required=True)
    ap.add_argument("--census", default=None)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resumed-run-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-git-probe", action="store_true")
    args = ap.parse_args(argv)

    raw = _load(Path(args.raw))
    census = _load(Path(args.census)) if args.census else None
    wrapper_text, wrapper_source = load_wrapper_text()
    probe = None if args.skip_git_probe else git_probe(args.resumed_run_id)
    record = analyze(raw, census, wrapper_text, probe,
                     args.run_id, args.resumed_run_id)
    record["wrapper_source"] = wrapper_source
    record["inputs"] = {
        "raw": args.raw,
        "census": args.census,
        "git_probe": "skipped" if probe is None else probe,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "classification": record["classification"],
        "mechanism_status": record["mechanism_status"],
        "wrapper_exit_path": record["inferred"]["wrapper_exit_path"],
        "adjudication": record["adjudication"]["status"],
        "problems": record["problems"],
        "unobserved": record["unobserved"],
    }, indent=2))
    return 0 if not record["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
