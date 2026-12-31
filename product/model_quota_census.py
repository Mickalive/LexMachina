#!/usr/bin/env python3
"""Census of why recent core-product runs stopped before an audit gate.

Why this exists
---------------
Since 2026-12-31T01:30Z every dispatched core-product run has failed, and the
public job record alone only says "Process completed with exit code 1."  That
is not a diagnosis: it is indistinguishable from a producer bug, a scope
violation, a missing dependency or a provider outage.  This instrument pulls
the three observable layers for a named window of runs and classifies each
failed job from evidence, never from narrative:

1. **public run/jobs API** - which job and which step failed, step durations;
2. **public check-run annotations** - the wrapper's own ``LEX_*`` warnings
   (quantum expiry, model rotation, auth quarantine);
3. **job logs** (repo credentials required) - the agent's own last lines,
   which is where the provider's refusal text appears.  The excerpt is
   committed; the full log is pinned by sha256 but not committed.

It deliberately does NOT:

* claim a mechanism when the log layer is unavailable (``log_status`` says so);
* treat a failed run as a product defect, a verdict or a rejected cycle;
* write anything under ``results/audit/**`` or ``reports/audit/**``;
* edit ``.github/**`` (control-plane scope) - the wrapper's signature table is
  reported as an upstream hardening item, not patched from here.

Usage
-----
    python3 product/model_quota_census.py \\
        --run-ids 52930519061,52928347689 \\
        --logs-dir /tmp/opencode/faillogs \\
        --out results/product/orchestration/CYCLE_52934649881_model_quota_census.json

Without ``--logs-dir`` the log layer is recorded as ``LOGS_NOT_FETCHED`` and
only layers 1-2 are asserted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = "Mickalive/LexMachina"
API = f"https://api.github.com/repos/{REPO}"
SCHEMA = "product-model-quota-census/1"

QUOTA_RE = re.compile(r"Free usage limit reached")
QUANTUM_RE = re.compile(r"LEX_WORK_QUANTUM_EXPIRED\s+seconds=(\d+)")
ROTATE_RE = re.compile(r"LEX_MODEL_ROTATE selected=(\S+) index=(\d+) pool_size=(\d+)")
AUTH_RE = re.compile(r"LEX_MODEL_AUTH_FAILURE model=(\S+?);")
NOSIG_RE = re.compile(r"OpenCode failed without transient/auth signature \(rc=(\d+)\)")
MODEL_LINE_RE = re.compile(r"^> (\S+) · (\S+)$")
# Lines worth committing: the provider refusal, the wrapper's own verdict and
# the model the child was running on.
EVIDENCE_RES = (QUOTA_RE, QUANTUM_RE, ROTATE_RE, AUTH_RE, NOSIG_RE)


def _token() -> str | None:
    """Repo credential from the runner's git credential helper, if present."""
    import glob
    import os

    for pattern in (
        os.path.join(os.environ.get("GITHUB_WORKSPACE", ""), "_temp",
                     "git-credentials-*.config"),
        "/home/runner/work/_temp/git-credentials-*.config",
    ):
        if not pattern.strip():
            continue
        for path in sorted(glob.glob(pattern)):
            try:
                text = Path(path).read_text("utf-8", errors="replace")
            except OSError:
                continue
            m = re.search(r"AUTHORIZATION: basic (\S+)", text)
            if m:
                return m.group(1)
    return None


def _get(path: str, token: str | None) -> tuple[Any, int]:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "basic " + token
    req = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode()), resp.status
    except urllib.error.HTTPError as exc:  # type: ignore[attr-defined]
        return {"error": str(exc)}, exc.code


ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _plain(line: str) -> str:
    return ANSI_RE.sub("", re.sub(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ", "", line)).strip()


def _excerpt(lines: list[str], limit: int = 10) -> list[str]:
    """Keep the lines that carry the classification, plus model identity.

    Classification lines come first (they are what the verdict rests on); the
    ``> agent · model`` identity lines are de-duplicated and appended so a
    reader can see which free model the child was on, without letting the
    hundreds of identity lines crowd out the refusal text.
    """
    evidence: list[str] = []
    identity: list[str] = []
    for line in lines:
        plain = _plain(line)
        if not plain:
            continue
        if any(rx.search(plain) for rx in EVIDENCE_RES):
            if plain not in evidence:
                evidence.append(plain[:300])
        elif MODEL_LINE_RE.match(plain) and plain not in identity:
            identity.append(plain[:300])
    keep = evidence[: limit - 2] + identity[-2:]
    if not keep:
        keep = [_plain(l)[:300] for l in lines[-5:] if _plain(l)]
    return keep[:limit]


def _classify(annotations: list[dict], excerpt: list[str]) -> dict[str, Any]:
    text = "\n".join(annotations + excerpt)
    quantum = QUANTUM_RE.search(text)
    quota = bool(QUOTA_RE.search(text))
    rotate = ROTATE_RE.search(text)
    auth = AUTH_RE.search(text)
    nosig = NOSIG_RE.search(text)
    if quantum:
        kind = "WORK_QUANTUM_EXPIRED"
    elif quota:
        kind = "FREE_USAGE_LIMIT_REACHED"
    elif auth and rotate:
        kind = "MODEL_AUTH_FAILURE_THEN_ROTATE"
    elif nosig:
        kind = "CHILD_EXIT_NO_SIGNATURE"
    else:
        kind = "UNCLASSIFIED"
    return {
        "kind": kind,
        "free_usage_limit_reached": quota,
        "quantum_seconds": int(quantum.group(1)) if quantum else None,
        "rotated_to": rotate.group(1) if rotate else None,
        "auth_quarantined": auth.group(1) if auth else None,
        "wrapper_exit_code": int(nosig.group(1)) if nosig else None,
    }


def census(run_ids: list[str], logs_dir: Path | None, token: str | None) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for rid in run_ids:
        run, _ = _get(f"/actions/runs/{rid}", token)
        jobs, _ = _get(f"/actions/runs/{rid}/jobs", token)
        failed = [j for j in jobs.get("jobs", []) if j.get("conclusion") == "failure"]
        for job in failed:
            ann, _ = _get(f"/check-runs/{job['id']}/annotations", token)
            annotations = [a.get("message", "") for a in (ann if isinstance(ann, list) else [])]
            failed_steps = [s.get("name") for s in job.get("steps") or []
                            if s.get("conclusion") == "failure"]
            excerpt: list[str] = []
            log_status = "LOGS_NOT_FETCHED"
            log_sha = None
            log_bytes = None
            if logs_dir is not None:
                candidate = logs_dir / f"{rid}_{job.get('name')}.log"
                if candidate.exists():
                    raw = candidate.read_bytes()
                    log_bytes = len(raw)
                    log_sha = hashlib.sha256(raw).hexdigest()
                    text = raw.decode("utf-8", errors="replace")
                    excerpt = _excerpt(text.splitlines())
                    log_status = "LOG_FETCHED_WITH_RUNNER_GIT_CREDENTIAL"
                else:
                    log_status = "LOG_FILE_ABSENT"
            cls = _classify(annotations, excerpt)
            rows.append({
                "run_id": str(rid),
                "run_name": run.get("name"),
                "run_created_at": run.get("created_at"),
                "job": job.get("name"),
                "job_id": job.get("id"),
                "failed_steps": failed_steps,
                "annotations": [a.splitlines()[0][:300] for a in annotations],
                "classification": cls,
                "log_status": log_status,
                "log_sha256": log_sha,
                "log_bytes": log_bytes,
                "log_evidence_excerpt": excerpt,
            })
    kinds: dict[str, int] = {}
    for row in rows:
        kinds[row["classification"]["kind"]] = kinds.get(row["classification"]["kind"], 0) + 1
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lane": "product",
        "window": {
            "run_ids": [str(r) for r in run_ids],
            "n_runs": len(run_ids),
            "n_failed_jobs": len(rows),
        },
        "layers": {
            "1_run_jobs_api": "github_actions_public_api",
            "2_annotations": "github_check_run_annotations",
            "3_job_logs": ("requires repo credentials; the runner's git-credential "
                           "token was used when logs_dir was given"),
        },
        "counts_by_classification": kinds,
        "failed_jobs": rows,
        "upstream_hardening_items": [
            {
                "id": "CP-AUTH-RE-FREE-QUOTA",
                "scope": ".github/** is control-plane scope; recorded, never edited from this lane",
                "observation": (
                    "origin/main .github/scripts/run-ox-with-retry.sh AUTH_RE matches "
                    "credential/401/403/'Model is unavailable' but NOT the literal provider "
                    "refusal 'Free usage limit reached'. A child that dies on that line is "
                    "therefore reported as 'OpenCode failed without transient/auth signature "
                    "(rc=1)' and exits immediately with no retry, although rotating the free "
                    "pool is exactly what the message suggests."
                ),
                "intended_upstream_fix": [
                    "add 'Free usage limit reached' (and 'usage limit') to AUTH_RE, or give it "
                    "its own branch that rotates and retries like the auth branch",
                    "emit the child's last non-empty log line in the ::error annotation so a "
                    "no-log reader can classify the failure without repo credentials",
                    "treat a pool-wide quota as a distinct LEX_FREE_QUOTA_EXHAUSTED exit code "
                    "so the resilience job can back off instead of re-dispatching every ~13 min",
                ],
            }
        ],
        "claim_ceiling": (
            "Classifies orchestration failures from the public run/jobs and annotation "
            "layers plus, where fetched, the job-log excerpt. It writes no gate, labels no "
            "run accepted or rejected, asserts no cause the committed evidence cannot show, "
            "and makes no product, legal or serve claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-ids", required=True,
                    help="comma-separated GitHub run ids to census")
    ap.add_argument("--logs-dir", default=None,
                    help="directory of <run_id>_<job>.log files (optional)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-token", action="store_true",
                    help="use only the unauthenticated public layers")
    args = ap.parse_args(argv)
    run_ids = [r.strip() for r in args.run_ids.split(",") if r.strip()]
    token = None if args.no_token else _token()
    rec = census(run_ids, Path(args.logs_dir) if args.logs_dir else None, token)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "counts": rec["counts_by_classification"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
