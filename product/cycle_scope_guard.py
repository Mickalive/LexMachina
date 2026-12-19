#!/usr/bin/env python3
"""Fail closed when a producer cycle writes another run's claim-bearing files.

Why this exists
---------------
Run 50446642200 (snapshot ``ed6db674``) passed the workflow's *shell* write
scope - every path it touched is lane-legal - and still destroyed evidence:
its persisted delta was exactly seven files, all of them named for its
PREDECESSOR run 50444484969 (``reports/product/CYCLE_50444484969.md`` shrank
from 16348 to 3307 bytes, the content-family artifact from 291310 to 15838
bytes, and the predecessor's ``state/product.json`` block lost 139 lines),
while the run produced **no artifact under its own run id**.  The independent
audit of that run then died in 16 s with exit code 1 and no gate
(``AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE``), so the clobber was
never adjudicated.

The shell scope check cannot express "this path is lane-legal but belongs to a
different run".  This module is the missing contract, product-owned and
executable in seconds:

* every changed path whose filename encodes a run id must encode **this**
  run's id;
* the only foreign run ids allowed are the **resumed** run's, and only inside
  the two namespaces that legitimately name a predecessor:
  ``results/product/orchestration/`` (run/jobs snapshots and diagnoses) and
  ``results/product/audit_readiness/`` (the dossier is keyed by the resumed
  run);
* any other foreign-run path may only be **restored byte-identically** to the
  reference given with ``--restore-ref``.  Restoring destroyed claim-bearing
  bytes is a repair; rewriting them with new content is the defect.

It never writes ``results/audit/**`` or ``reports/audit/**`` (the independent
auditor's namespace) and never mints a gate.

Usage
-----
    python3 product/cycle_scope_guard.py \\
        --run-id 50447682700 --resumed-run-id 50446642200 \\
        --restore-ref origin/cycle/core/product/50444484969/team \\
        --out results/product/orchestration/CYCLE_50447682700_scope_guard.json

Exit codes: 0 clean, 1 violation, 2 usage/ref error.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

SCHEMA = "product-cycle-scope-guard/1"

#: Namespaces whose files legitimately carry the RESUMED run id.
RESUMED_NAMESPACES: tuple[str, ...] = (
    "results/product/orchestration/",
    "results/product/audit_readiness/",
)

#: ``CYCLE_50444484969.md``, ``.../server_slice/50444484969/summary.json``.
RUN_ID_RE = re.compile(r"(?<!\d)(\d{9,14})(?!\d)")

VERDICT_OK = "OK"
VERDICT_OWN = "OWN_RUN"
VERDICT_RESUMED = "RESUMED_RUN_DIAGNOSIS"
VERDICT_RESTORED = "FOREIGN_RUN_RESTORED"
VERDICT_FOREIGN = "FOREIGN_RUN_WRITE"


def run_ids_in_path(path: str) -> list[str]:
    """Run-id-looking tokens in a path (8-digit dates are deliberately not ids)."""
    return RUN_ID_RE.findall(path)


def classify(path: str, run_id: str, resumed_run_id: str = "") -> str:
    """Classify one changed path against the current and resumed run ids."""
    ids = run_ids_in_path(path)
    if not ids:
        return VERDICT_OK
    if run_id in ids:
        return VERDICT_OWN
    if resumed_run_id and resumed_run_id in ids:
        if any(path.startswith(ns) for ns in RESUMED_NAMESPACES):
            return VERDICT_RESUMED
        return VERDICT_FOREIGN
    return VERDICT_FOREIGN


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, check=check,
                          capture_output=True, text=True)


def changed_paths(repo: Path, baseline: str | None) -> list[str]:
    """Paths changed in the worktree, or ``baseline..HEAD`` when given.

    ``git status`` covers uncommitted work (what the persist step commits);
    the baseline form covers an already-persisted snapshot.
    """
    if baseline:
        proc = git(repo, "diff", "--name-only", f"{baseline}...HEAD")
        proc2 = git(repo, "status", "--porcelain", "-uall", check=False)
        out = set(proc.stdout.splitlines())
        for line in proc2.stdout.splitlines():
            if len(line) >= 4:
                out.add(line[3:])
        return sorted(p for p in out if p)
    proc = git(repo, "status", "--porcelain", "-uall")
    return sorted({ln[3:] for ln in proc.stdout.splitlines() if len(ln) >= 4})


def restore_ok(repo: Path, ref: str, path: str) -> bool:
    """True when the worktree bytes equal ``ref``'s bytes for ``path``."""
    show = git(repo, "show", f"{ref}:{path}", check=False)
    if show.returncode != 0:
        return False
    worktree = (repo / path)
    if not worktree.exists():
        return False
    return worktree.read_bytes() == show.stdout.encode("utf-8", "surrogateescape")


def guard(paths: list[str], run_id: str, resumed_run_id: str = "",
          allow: tuple[str, ...] = ()) -> dict:
    """Classify paths; violations are foreign writes that are not restorations."""
    records = []
    for path in paths:
        verdict = classify(path, run_id, resumed_run_id)
        records.append({"path": path, "run_ids": run_ids_in_path(path),
                        "verdict": verdict,
                        "allowed": verdict in (VERDICT_OK, VERDICT_OWN,
                                               VERDICT_RESUMED)
                        or path in allow})
    violations = [r for r in records if not r["allowed"]]
    return {"schema": SCHEMA, "run_id": run_id,
            "resumed_run_id": resumed_run_id, "n_paths": len(records),
            "records": records, "violations": violations,
            "clean": not violations}


def run_check(repo: Path, run_id: str, resumed_run_id: str, baseline: str | None,
              restore_ref: str | None, allow: tuple[str, ...]) -> dict:
    paths = changed_paths(repo, baseline)
    result = guard(paths, run_id, resumed_run_id, allow=allow)
    if restore_ref:
        for record in result["records"]:
            if record["verdict"] == VERDICT_FOREIGN:
                if restore_ok(repo, restore_ref, record["path"]):
                    record["verdict"] = VERDICT_RESTORED
                    record["allowed"] = True
                    record["restored_to"] = restore_ref
        result["violations"] = [r for r in result["records"] if not r["allowed"]]
        result["clean"] = not result["violations"]
    result["restore_ref"] = restore_ref
    result["baseline"] = baseline
    result["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resumed-run-id", default="")
    ap.add_argument("--baseline", default=None,
                    help="git ref whose..HEAD delta to inspect (default: worktree)")
    ap.add_argument("--restore-ref", default=None,
                    help="ref that foreign-run paths must match byte-for-byte")
    ap.add_argument("--allow", action="append", default=[],
                    help="path allowed despite a foreign run id (repeatable)")
    ap.add_argument("--repo", default=str(REPO_ROOT))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    repo = Path(args.repo)
    try:
        result = run_check(repo, args.run_id, args.resumed_run_id, args.baseline,
                           args.restore_ref, tuple(args.allow))
    except subprocess.CalledProcessError as exc:  # bad ref / not a repo
        print(f"cycle_scope_guard: git failure: {exc.stderr.strip()}", file=sys.stderr)
        return 2

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    if result["clean"]:
        print(f"[PASS] cycle scope clean: {result['n_paths']} changed path(s), "
              f"run {args.run_id}")
        return 0
    print(f"[FAIL] {len(result['violations'])} foreign-run write(s):",
          file=sys.stderr)
    for v in result["violations"]:
        print(f"  {v['path']}  verdict={v['verdict']} run_ids={v['run_ids']}",
              file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
