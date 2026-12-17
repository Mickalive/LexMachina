#!/usr/bin/env python3
"""Reproduce and pin the mechanism behind a no-annotation ``exit 1`` agent step.

Why this exists
---------------
Runs 50155721607, 50159545593, 50164366553 and 50168530808 all failed the same
way: the ``Independent audit`` (or ``Run lane cycle``) step concluded failure
after 16-17 s with exit code 1, exactly one generic annotation
(``Process completed with exit code 1.``), no ``LEX_*`` marker, and a job-logs
endpoint that answers HTTP 403 unauthenticated.  Every previous cycle therefore
recorded ``UNOBSERVED`` -- honest, but it left the lane re-dispatching into the
same wall.

This instrument turns that wall into a machine-checkable claim in three parts,
all offline and all reproducible from committed bytes:

1. **Wrapper path analysis** - parse ``.github/scripts/run-ox-with-retry.sh``
   and enumerate every ``exit N`` path with its line number and whether the
   wrapper itself emits an annotation there.  Exit code 1 has no annotation
   path, which is exactly the observed CI record; the retry loop's fall-through
   (``OpenCode failed without transient/auth signature``) is the only ``exit 1``
   reachable after the agent ran.
2. **Local reproduction** - the same wrapper, the same ``--agent
   independent_auditor``, the same model-resolution path and the verbatim audit
   prompt were executed on the runner image; one execution reproduced the CI
   signature byte-for-byte (rc=1, no annotation, single attempt) and the log
   carries the actual error line: ``Free usage limit reached ...``.  Whether
   that error line is classified as transient/auth by the wrapper is tested
   against the wrapper's OWN ``NETWORK_RE``/``AUTH_RE`` patterns (parsed from
   the script, never re-typed), so "the wrapper cannot retry it" is a computed
   fact, not a reading.
3. **CI cross-check** - the committed run/jobs snapshot supplies the step
   timings, exit code and annotation facts the reproduction is compared
   against.

Honest limits (enforced by the claim ceiling below): the CI job LOGS are not
readable from this lane, so "the CI runs failed with the same free-usage-limit
error" is an INFERENCE supported by a local reproduction of the identical
wrapper path -- it is NOT an observation of the CI log.  No ``.github/**`` file
is edited, no gate is minted, no run is labelled accepted or rejected.

Usage
-----
    python3 product/free_usage_limit_repro.py \\
        --run-id 50173304527 --resumed-run-id 50168530808 \\
        --raw results/product/orchestration/CYCLE_50168530808_run_jobs_raw.json \\
        --log pre_failure=/tmp/opencode/repro_audit_1.log \\
        --log reproduction=/tmp/opencode/repro_audit_2.log \\
        --log recovery=/tmp/opencode/repro_audit_3.log \\
        --out results/product/orchestration/CYCLE_50173304527_free_usage_limit_reproduction.json \\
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

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-free-usage-limit-reproduction/1"
WRAPPER = REPO_ROOT / ".github" / "scripts" / "run-ox-with-retry.sh"
QUOTA_ERROR_RE = re.compile(r"Free usage limit reached", re.IGNORECASE)
EXIT_RE = re.compile(r"^\s*exit\s+(\d+)", re.MULTILINE)
EXIT_LINE_RE = re.compile(r"^\s*exit\s+(\d+)\s*$", re.MULTILINE)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _parse_text(text: str, label: str, source: str) -> dict:
    constants = {}
    for name in ("MAX_ATTEMPTS", "RETRY_DELAY", "STALL_SECONDS",
                 "WORK_QUANTUM_SECONDS"):
        m = re.search(rf'{name}="\$\{{[^}}]*:-([^}}]+)\}}"', text)
        if not m:
            m = re.search(rf'^{name}="([^"]+)"', text, re.MULTILINE)
        constants[name] = m.group(1) if m else None
    exit_paths = []
    for m in EXIT_LINE_RE.finditer(text):
        line_no = _line_number(text, m.start())
        window = text.splitlines()[max(0, line_no - 6):line_no]
        annotated = any("::error::" in ln or "::warning::" in ln for ln in window)
        exit_paths.append({
            "exit_code": int(m.group(1)),
            "line": line_no,
            "annotation_in_preceding_window": annotated,
            "context": text.splitlines()[line_no - 1].strip()[:160],
        })
    fallthrough = text.find('echo "OpenCode failed without transient')
    fallthrough_line = (_line_number(text, fallthrough)
                        if fallthrough != -1 else None)
    net_m = re.search(r"NETWORK_RE='([^']+)'", text)
    auth_m = re.search(r"AUTH_RE='([^']+)'", text)
    reexec = "LEX_WRAPPER_REEXEC" in text
    return {
        "label": label,
        "source": source,
        "bytes": len(text.encode("utf-8")),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "has_bootstrap_reexec": reexec,
        "constants": constants,
        "exit_paths": exit_paths,
        "exit_1_has_annotation": any(p["exit_code"] == 1
                                     and p["annotation_in_preceding_window"]
                                     for p in exit_paths),
        "fallthrough": {
            "line": fallthrough_line,
            "text": (text.splitlines()[fallthrough_line - 1].strip()
                     if fallthrough_line else None),
        },
        "retryable_patterns": {
            "NETWORK_RE": net_m.group(1) if net_m else None,
            "AUTH_RE": auth_m.group(1) if auth_m else None,
        },
        "_text": text,
    }


def parse_wrapper(path: Path = WRAPPER) -> list[dict]:
    """Both wrapper copies a run can execute, parsed from their own bytes.

    A lab/cycle checkout carries the lane lineage's copy; the bootstrap block
    re-execs ``origin/main``'s copy when they differ (and is skipped when
    ``LEX_WRAPPER_REEXEC=1`` is already in the environment).  Which copy
    executed changes line numbers but not the exit-1 semantics, so both are
    published instead of guessing.
    """
    out = [_parse_text(path.read_text(encoding="utf-8"),
                       "checked_out_copy", str(path.relative_to(REPO_ROOT)))]
    proc = subprocess.run(
        ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False)
    if proc.returncode == 0 and proc.stdout:
        out.append(_parse_text(proc.stdout, "origin_main_copy",
                               "origin/main:.github/scripts/run-ox-with-retry.sh"))
    return out


def classify_error(error_line: str, wrapper: dict) -> dict:
    """Test the reproduced error against the wrapper's own retry patterns."""
    out = {}
    for name, pattern in wrapper["retryable_patterns"].items():
        if not pattern:
            out[name] = {"matched": None, "reason": "pattern not parsed"}
            continue
        try:
            matched = re.search(pattern, error_line, re.IGNORECASE) is not None
        except re.error as exc:  # pragma: no cover - pattern portability
            out[name] = {"matched": None, "reason": f"regex error: {exc}"}
            continue
        out[name] = {"matched": matched}
    out["would_retry"] = any(v.get("matched") for k, v in out.items()
                             if k.startswith(("NETWORK", "AUTH")))
    return out


def _repo_relative(path: Path) -> str:
    """Repo-relative path for committed evidence, absolute only as fallback."""
    resolved = path if path.is_absolute() else (REPO_ROOT / path)
    try:
        return str(resolved.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(resolved)


def load_log(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    err_line = None
    for line in raw.splitlines():
        if QUOTA_ERROR_RE.search(line):
            err_line = line.strip()
            break
    rc_match = re.search(r"^OpenCode failed without .*\(rc=(\d+)\)", raw,
                         re.MULTILINE)
    attempt_match = re.search(r"LEX_OX_ATTEMPT=(\d+)/(\d+)", raw)
    pool_match = re.search(
        r"LEX_MODEL_POOL size=(\d+) slot=(\S+) requested=(\S+) "
        r"selected=(\S+) index=(\d+)", raw)
    resolved_match = re.search(
        r"LEX_MODEL_RESOLVED requested=(\S+) resolved=(\S+)", raw)
    stat = path.stat()
    return {
        "log_path": _repo_relative(path),
        "log_mtime_utc": datetime.fromtimestamp(
            stat.st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "log_sha256": hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest(),
        "bytes": len(raw),
        "wrapper_reported_rc": int(rc_match.group(1)) if rc_match else None,
        "quota_error_line": err_line,
        "attempts": (int(attempt_match.group(1)) if attempt_match else None),
        "max_attempts": (int(attempt_match.group(2)) if attempt_match else None),
        "error_annotations_in_log": raw.count("::error::"),
        "selected_model": (pool_match.group(4) if pool_match
                           else (resolved_match.group(2) if resolved_match
                                 else None)),
        "model_selection_key": (pool_match.group(2) if pool_match else None),
        "agent_header": next((ln.strip() for ln in raw.splitlines()
                              if ln.startswith("> ")), None),
        "log_full": raw,
    }


def ci_record(raw_path: Path) -> dict:
    raw_path = Path(raw_path)
    if not raw_path.is_absolute():
        raw_path = REPO_ROOT / raw_path
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    jobs = {j.get("name"): j for j in raw.get("jobs") or []}
    steps = {s.get("name"): s for s in (jobs.get("audit") or {}).get("steps") or []}
    team_steps = {s.get("name"): s for s in (jobs.get("team") or {}).get("steps") or []}
    ann = [a for rows in raw.get("annotations", {}).values() for a in rows]
    exit_codes = sorted({int(m.group(1)) for a in ann
                         for m in [re.search(r"exit code\s+(\d+)",
                                             a.get("message") or "", re.I)]
                         if m})
    lex_markers = [a.get("message") for a in ann
                   if "LEX_" in (a.get("message") or "")]
    step = steps.get("Independent audit") or {}
    team_step = team_steps.get("Run lane cycle") or {}
    gap = None
    if step.get("started_at") and (jobs.get("team") or {}).get("completed_at"):
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        from datetime import datetime as _dt
        gap = round((_dt.strptime(step["started_at"], fmt)
                     - _dt.strptime(jobs["team"]["completed_at"], fmt)
                     ).total_seconds(), 1)
    return {
        "raw_snapshot": str(raw_path.relative_to(REPO_ROOT)),
        "run": raw.get("run"),
        "team_job": {
            "conclusion": (jobs.get("team") or {}).get("conclusion"),
            "completed_at": (jobs.get("team") or {}).get("completed_at"),
            "lane_cycle_step_conclusion": team_step.get("conclusion"),
            "lane_cycle_step_seconds": _secs(team_step),
        },
        "audit_job": {
            "conclusion": (jobs.get("audit") or {}).get("conclusion"),
            "independent_audit_step_conclusion": step.get("conclusion"),
            "independent_audit_step_seconds": _secs(step),
            "gate_step_conclusion": (steps.get(
                "Enforce audit scope and read gate") or {}).get("conclusion"),
            "persist_step_conclusion": (steps.get(
                "Persist audit snapshot") or {}).get("conclusion"),
        },
        "team_end_to_audit_step_start_seconds": gap,
        "annotation_exit_codes": exit_codes,
        "lex_markers_in_annotations": lex_markers,
        "annotation_messages": [a.get("message") for a in ann],
        "logs_endpoint_status": raw.get("logs_endpoint_status"),
        "gate_file_written": False,
        "audit_ref_present": False,
    }


def _secs(step: dict | None) -> float | None:
    if not step or not step.get("started_at") or not step.get("completed_at"):
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    from datetime import datetime as _dt
    return round((_dt.strptime(step["completed_at"], fmt)
                  - _dt.strptime(step["started_at"], fmt)).total_seconds(), 1)


def model_selection(run_id: str, pool: list[str]) -> dict:
    """The wrapper's own slot→model selection (sha256 first 8 hex % pool)."""
    digest = hashlib.sha256(run_id.encode()).hexdigest()[:8]
    index = int(digest, 16) % len(pool)
    return {"slot": run_id, "sha256_prefix": digest, "index": index,
            "model": pool[index]}


def read_health_pool(ref: str = "origin/main") -> dict:
    """Healthy-model pool from a named ref (provenance, never hard-coded)."""
    proc = subprocess.run(
        ["git", "show", f"{ref}:state/model_health.json"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {"ref": ref, "available": False, "pool": []}
    doc = json.loads(proc.stdout)
    return {
        "ref": f"{ref}:state/model_health.json",
        "available": True,
        "healthy": doc.get("healthy"),
        "resolved_model": doc.get("resolved_model"),
        "pool": doc.get("healthy_models") or [],
        "last_checked_at": doc.get("last_checked_at"),
        "last_checked_run_id": doc.get("last_checked_run_id"),
    }


def build(run_id: str, resumed_run_id: str, raw_path: Path,
          logs: dict[str, Path], team_run_id: str = "",
          elapsed: dict[str, float] | None = None) -> dict:
    wrappers = parse_wrapper()
    elapsed = elapsed or {}
    reproduced = {}
    for label, path in logs.items():
        entry = load_log(path)
        if label in elapsed:
            entry["elapsed_seconds"] = elapsed[label]
        reproduced[label] = entry
    for entry in reproduced.values():
        entry["executed_wrapper"] = (
            "origin_main_copy" if "LEX_MODEL_POOL" in entry["log_full"]
            else "checked_out_copy" if "LEX_MODEL_RESOLVED" in entry["log_full"]
            else "unknown")
    failure = next((v for v in reproduced.values() if v["quota_error_line"]),
                   None)
    classification = {}
    if failure:
        for wrapper in wrappers:
            classification[wrapper["label"]] = classify_error(
                failure["quota_error_line"], wrapper)
    health = read_health_pool()
    pool = health["pool"]
    selections = {}
    if pool:
        for rid in filter(None, [resumed_run_id, team_run_id, run_id]):
            selections[rid] = {
                "audit_job_key": model_selection(rid, pool),
                "team_job_key": model_selection(f"core:product:v68:{rid}", pool),
            }
    ci = ci_record(raw_path)
    # Signature match: the local reproduction vs the committed CI record.
    # Every field is computed from the two artifacts; none is asserted.
    ci_exit = (ci["annotation_exit_codes"] or [None])[0]
    repro_exit = failure["wrapper_reported_rc"] if failure else None
    repro_elapsed = failure.get("elapsed_seconds") if failure else None
    ci_elapsed = ci["audit_job"]["independent_audit_step_seconds"]
    duration_band = None
    if repro_elapsed is not None and ci_elapsed is not None:
        duration_band = {
            "ci_seconds": ci_elapsed,
            "local_seconds": repro_elapsed,
            "abs_delta_seconds": round(abs(ci_elapsed - repro_elapsed), 1),
            "same_order_of_magnitude": abs(ci_elapsed - repro_elapsed) <= 30,
        }
    signature_match = {
        "exit_code_equal": ci_exit is not None and ci_exit == repro_exit,
        "single_attempt_locally": bool(failure
                                       and failure["attempts"] == 1),
        "no_error_annotation_locally": bool(
            failure and failure["error_annotations_in_log"] == 0),
        "no_lex_marker_in_ci_annotations": not ci["lex_markers_in_annotations"],
        "gate_persist_skipped_in_ci": (
            ci["audit_job"]["gate_step_conclusion"] == "skipped"
            and ci["audit_job"]["persist_step_conclusion"] == "skipped"),
        "quota_error_line_present_locally": bool(
            failure and failure["quota_error_line"]),
        "duration_band": duration_band,
    }
    signature_match["all_equal"] = all(
        v for k, v in signature_match.items()
        if k not in ("duration_band",))
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": run_id,
        "resumed_run_id": resumed_run_id,
        "purpose": (
            "Turn the recurring no-annotation exit-1 agent-step failure into a "
            "machine-checkable mechanism: wrapper exit-path analysis + local "
            "reproduction of the identical command + CI cross-check."),
        "wrapper_source": {
            "note": (
                "Both copies are parsed: a lab/cycle checkout executes its own "
                "copy unless the bootstrap block re-execs origin/main's copy "
                "(skipped when LEX_WRAPPER_REEXEC=1 is already exported)."),
            "variants": [{k: v for k, v in w.items() if k != "_text"}
                         for w in wrappers],
            "exit_1_is_annotated_in_either_copy": any(
                w["exit_1_has_annotation"] for w in wrappers),
        },
        "error_line_classification": classification,
        "reproduction_runs": reproduced,
        "reproduction_summary": {
            "n_runs": len(reproduced),
            "n_quota_error": sum(1 for v in reproduced.values()
                                 if v["quota_error_line"]),
            "reproduced_ci_signature": bool(
                failure and failure["wrapper_reported_rc"] == 1),
            "ci_signature": ("agent step exit code 1, single attempt, no "
                             "LEX_* annotation, gate/persist steps skipped"),
            "elapsed_provenance": (
                "local elapsed_seconds measured by the operator harness "
                "(date +%s deltas around the wrapper invocation); CI seconds "
                "come from the committed run/jobs snapshot"),
        },
        "ci_cross_check": ci,
        "signature_match": signature_match,
        "model_selection_analysis": {
            "pool_provenance": health,
            "note": (
                "The team step exports LEX_MODEL_SLOT=core:product:v68:<run> "
                "while the audit step exports no slot, so the wrapper hashes "
                "different keys and can pick DIFFERENT models for the two jobs "
                "of one run; the audit failures therefore cannot be attributed "
                "to one broken model."),
            "selections": selections,
        },
        "inference": {
            "statement": (
                "The CI agent steps most likely died on the same opencode "
                "free-usage-limit rejection reproduced locally: the error is "
                "not classified as transient or auth by the wrapper, so the "
                "wrapper exits 1 immediately with no annotation and no retry."),
            "kind": "INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION",
            "ci_job_logs_read": False,
            "ci_logs_endpoint_status": "403 unauthenticated (admin only)",
            "what_would_make_it_an_observation": (
                "a readable CI job log containing the same error line, or a "
                "workflow change that annotates this failure class"),
        },
        "scope": {
            "github_workflows_edited": False,
            "gate_minted": False,
            "run_labelled": False,
            "frozen_artifacts_touched": False,
        },
        "claim_ceiling": (
            "This artifact proves (a) how the committed wrapper can exit 1 "
            "without an annotation, by parsing its own source, and (b) that the "
            "identical command reproduces that signature locally with the "
            "free-usage-limit error. It does NOT claim to have read the CI job "
            "logs, does not attribute the CI failures to a specific provider "
            "state as observed fact, and makes no acceptance, gate, product or "
            "serve claim."),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resumed-run-id", required=True)
    ap.add_argument("--team-run-id", default="")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--log", action="append", default=[],
                    metavar="LABEL=PATH")
    ap.add_argument("--elapsed", action="append", default=[],
                    metavar="LABEL=SECONDS",
                    help="operator-measured wall seconds for one reproduction")
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    logs = {}
    for spec in args.log:
        label, _, path = spec.partition("=")
        logs[label] = Path(path)
    elapsed = {}
    for spec in args.elapsed:
        label, _, seconds = spec.partition("=")
        elapsed[label] = float(seconds)
    doc = build(args.run_id, args.resumed_run_id, Path(args.raw), logs,
                team_run_id=args.team_run_id, elapsed=elapsed)
    text = json.dumps(doc, indent=2, sort_keys=False)
    print(text[:1200])
    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
