#!/usr/bin/env python3
"""Preflight for the ``Enforce lane write scope`` guard of core-lane.yml.

WHY THIS EXISTS (cycle 51874691823, direction v68)
--------------------------------------------------
Run 51873947997 produced valid work and then FAILED its team job at
``Enforce lane write scope`` (exit 3) because the producer had written two
auditor-namespace files (``results/audit/evaluation/CYCLE_51873947997_GATE.json``
and ``reports/audit/evaluation/CYCLE_51873947997.md``) into its own workspace.
``Persist team snapshot`` runs under ``if: always()``, so the snapshot survived
and the audit/integrate jobs were skipped: a whole cycle of valid work was
thrown away by a guard that only inspects ``git status``.

This script replays that guard byte-for-byte BEFORE the workflow does, so a
producer can run it itself and stay inside scope.  It is derived from the
control-plane workflow blob pinned below; when the pinned blob no longer
matches ``origin/main`` the script reports the drift instead of silently
pretending its rule is current (``.github/**`` is control-plane scope and is
never edited by a lane).

Usage:
    python -m evaluation.write_scope_preflight --lane evaluation
    python -m evaluation.write_scope_preflight --lane evaluation --porcelain-file /tmp/status.txt

Exit codes: 0 = no violation, 3 = violation (mirrors the workflow's exit 3),
2 = environment/inputs unavailable.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Blob of .github/workflows/core-lane.yml on origin/main at the time this
# preflight was written (cycle 51874691823).  Verified by the resume script.
PINNED_WORKFLOW_BLOB = "875fab3f584532bd511a0c44003eebf39f3b5de0"

_LANE_CODE = {
    "corpus": "corpus",
    "legal-distance": "legal_distance",
    "fractal-map": "fractal_map",
    "evaluation": "evaluation",
    "product": "product",
}
# Verbatim from core-lane.yml's case pattern (the workflow's own ordering).
_TAIL_RULES = (
    'requirements.txt|pyproject.toml|uv.lock) [[ "$LANE" == product ]] || BAD+="$p\\n" ;;',
)


def classify(path: str, lane: str) -> bool:
    """True when the path is ALLOWED.  Mirrors the workflow case statement.

    One deliberate, strictly-safer-than-the-workflow addition: any path whose
    segments contain ``.`` or ``..`` is DENIED.  ``git status --porcelain``
    never emits such paths (git reports repository-normalised paths), so this
    cannot fire on a real worktree; it only stops the preflight itself from
    being fed a traversal string such as ``evaluation/../state/product.json``
    that would otherwise satisfy the ``evaluation/*`` prefix rule.  Being
    stricter than the control-plane rule can only raise a false alarm, never
    hide a violation.
    """
    code = _LANE_CODE.get(lane)
    if code is None:
        raise ValueError(f"unknown lane {lane!r}")
    allowed = (
        f"{code}/*",
        f"tests/{lane}/*",
        f"results/{lane}/*",
        f"reports/{lane}/*",
        f"state/{lane}.json",
        f"data/{lane}/*",
    )
    if path == "":
        return True
    if any(seg in (".", "..") for seg in path.split("/")):
        return False
    for pat in allowed:
        # shell case glob: only trailing '*' is used by the workflow
        if pat.endswith("/*"):
            if path.startswith(pat[:-1]):
                return True
        elif path == pat:
            return True
    if lane != "product" and path in ("requirements.txt", "pyproject.toml", "uv.lock"):
        return False
    if lane == "product" and path in ("requirements.txt", "pyproject.toml", "uv.lock"):
        return True
    return False


def live_porcelain() -> list[str]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=REPO, capture_output=True, text=True, check=True,
    ).stdout
    return [ln for ln in out.splitlines() if ln.strip()]


def workflow_blob(repo: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "origin/main:.github/workflows/core-lane.yml"],
            cwd=repo, capture_output=True, text=True, check=True,
        ).stdout.strip() or None
    except Exception:
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", default="evaluation")
    ap.add_argument("--porcelain-file", default=None,
                    help="read porcelain lines from a file instead of running git")
    ap.add_argument("--out", default=None, help="write the JSON record here")
    args = ap.parse_args(argv)

    try:
        if args.porcelain_file:
            lines = [ln.rstrip("\n")
                     for ln in Path(args.porcelain_file).read_text().splitlines()
                     if ln.strip()]
            source = f"file:{args.porcelain_file}"
        else:
            lines = live_porcelain()
            source = "git status --porcelain -uall (live worktree)"
    except Exception as exc:
        print(f"PREFLIGHT_UNAVAILABLE: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    # The workflow slices the porcelain line with ${line:3} (3-char prefix).
    paths = [ln[3:] for ln in lines]
    violations = [p for p in paths if not classify(p, args.lane)]
    blob = workflow_blob(REPO)

    record = {
        "schema": "lex-evaluation-write-scope-preflight/1",
        "lane": args.lane,
        "source": source,
        "n_status_lines": len(paths),
        "n_violations": len(violations),
        "violations": violations,
        "verdict": "SCOPE_CLEAN" if not violations else "SCOPE_VIOLATION",
        "workflow_rule_source": ".github/workflows/core-lane.yml (control plane, read-only)",
        "pinned_workflow_blob": PINNED_WORKFLOW_BLOB,
        "observed_workflow_blob": blob,
        "workflow_rule_current": blob == PINNED_WORKFLOW_BLOB,
        "note": ("the pinned blob differs from origin/main: this preflight still replays "
                 "the rule it was derived from and the drift is disclosed here, never hidden"),
        "tail_rules_verbatim": list(_TAIL_RULES),
        "exit_code_contract": {0: "no violation", 3: "violation (workflow exit 3)",
                               2: "inputs unavailable"},
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps(record, sort_keys=True))
    return 0 if not violations else 3


if __name__ == "__main__":
    raise SystemExit(main())
