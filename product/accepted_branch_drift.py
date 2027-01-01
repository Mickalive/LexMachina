#!/usr/bin/env python3
"""Read-only disclosure of accepted-branch drift for the product lane.

Why this exists
---------------
Factory-wide requirement 4 says a cycle is accepted only when BOTH halves
hold: an independent ``gate=PASS`` on the cycle's audit ref AND an
``accept product cycle <run_id>`` commit on ``lab/<lane>``.  The lane state
therefore publishes an accepted pointer (``accepted_run_id`` /
``accepted_commit``).  That pointer can be perfectly honest while the
*accepted branch itself* has moved past it: a branch checkout is what the
next auditor diffs against, so a branch whose head is an unaccepted producer
commit makes the accepted base disagree with the accepted pointer.

This instrument measures exactly that disagreement, from git and
``state/product.json`` alone:

* the accepted ref's head (sha / subject / author / date);
* the most recent ``accept product cycle`` commit on it;
* every commit after that accept commit (the unadjudicated tail);
* whether the state pointer names that accept commit;
* whether an in-tree gate file exists for each tail run id (half (a) of
  requirement 4 is only checkable in-tree for commits already on the branch).

It is strictly read-only: it never fetches, never moves or rewrites a ref,
never writes into ``results/audit/**`` or ``reports/audit/**``, never mints
a gate and never labels a run accepted or rejected.  Its verdict is a
*disclosure*, not a promotion decision, and the remedy belongs to the
control plane / integrator, never to this lane.

Usage
-----
    python3 product/accepted_branch_drift.py \\
        --state state/product.json \\
        --ref origin/lab/product \\
        --out results/product/orchestration/CYCLE_53107716711_accepted_branch_drift.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-accepted-branch-drift/1"
ACCEPT_RE = re.compile(r"^accept product cycle (\d+)$")
PRODUCER_RE = re.compile(r"^product cycle (\d+)(?:[: ].*)?$")
FIELD_SEP = "\x1f"


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(ROOT),
                          capture_output=True, text=True, check=False)


def _rev(ref: str) -> str | None:
    p = _git("rev-parse", "--verify", "--quiet", ref)
    return p.stdout.strip() or None if p.returncode == 0 else None


def _log(ref: str, limit: int | None = None) -> list[dict[str, str]]:
    cmd = ["log", f"--format=%H{FIELD_SEP}%an{FIELD_SEP}%aI{FIELD_SEP}%s", ref]
    if limit is not None:
        cmd.insert(1, f"-{limit}")
    p = _git(*cmd)
    if p.returncode != 0:
        return []
    out: list[dict[str, str]] = []
    for line in p.stdout.splitlines():
        if not line.strip():
            continue
        sha, author, when, subject = (line.split(FIELD_SEP) + [""] * 4)[:4]
        out.append({"sha": sha, "author": author, "date": when,
                    "subject": subject})
    return out


def measure(state_path: Path, ref: str) -> dict[str, Any]:
    state_path = Path(state_path)
    if not state_path.is_absolute():
        state_path = ROOT / state_path
    head_sha = _rev(ref)
    commits = _log(ref) if head_sha else []
    state = json.loads(state_path.read_text(encoding="utf-8"))

    last_accept_idx = next(
        (i for i, c in enumerate(commits) if ACCEPT_RE.match(c["subject"])),
        None)
    last_accept = commits[last_accept_idx] if last_accept_idx is not None else None
    tail = commits[:last_accept_idx] if last_accept_idx is not None else commits
    head = commits[0] if commits else None

    tail_runs: list[dict[str, Any]] = []
    for commit in tail:
        m = PRODUCER_RE.match(commit["subject"])
        run_id = m.group(1) if m else None
        gate = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{run_id}_GATE.json") if run_id else None
        tail_runs.append({
            "sha": commit["sha"],
            "subject": commit["subject"],
            "author": commit["author"],
            "date": commit["date"],
            "run_id": run_id,
            "gate_file_in_tree": bool(gate and gate.is_file()),
        })

    pointer_commit = str(state.get("accepted_commit") or "")
    pointer_run = str(state.get("accepted_run_id") or "")
    head_is_accept = bool(head and ACCEPT_RE.match(head["subject"]))
    drift = bool(head_sha and (last_accept is None
                               or head_sha != last_accept["sha"]))
    unadjudicated = [c for c in tail if not ACCEPT_RE.match(c["subject"])]

    if drift and unadjudicated:
        verdict = "ACCEPTED_BRANCH_CARRIES_UNADJUDICATED_COMMITS"
    elif drift:
        verdict = "ACCEPTED_BRANCH_HEAD_NOT_AN_ACCEPT_COMMIT"
    else:
        verdict = "ACCEPTED_BRANCH_HEAD_IS_ACCEPT_COMMIT"

    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ref": ref,
        "state_path": str(state_path.relative_to(ROOT)),
        "head": head,
        "last_accept": last_accept,
        "head_is_accept_commit": head_is_accept,
        "accept_commit_count": sum(1 for c in commits
                                   if ACCEPT_RE.match(c["subject"])),
        "post_accept_commit_count": len(tail),
        "post_accept_unadjudicated_count": len(unadjudicated),
        "post_accept_commits": tail_runs,
        "state_pointer": {
            "accepted_run_id": pointer_run,
            "accepted_commit": pointer_commit,
        },
        "state_pointer_names_last_accept": bool(
            pointer_commit and last_accept
            and last_accept["sha"].startswith(pointer_commit)),
        "state_pointer_names_head": bool(
            pointer_commit and head_sha
            and head_sha.startswith(pointer_commit)),
        "requirement_4_half_b_present_for_head": head_is_accept,
        "drift": drift,
        "verdict": verdict,
        "remedy_owner": (
            "control plane / integrator: an accepted branch may only be moved "
            "by the integrate job after an independent gate=PASS; this "
            "instrument never moves it"),
        "claim_ceiling": (
            "Read-only disclosure computed from git history and "
            "state/product.json. It moves no ref, writes no audit path, mints "
            "no gate, scores no frozen bar and labels no run accepted or "
            "rejected; it asserts only which commits sit on the accepted "
            "branch and whether the state pointer still names the last "
            "accept commit."),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", default="state/product.json")
    ap.add_argument("--ref", default="origin/lab/product")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    report = measure(Path(args.state), args.ref)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "ref", "verdict", "drift", "post_accept_commit_count",
        "post_accept_unadjudicated_count", "state_pointer_names_last_accept",
        "state_pointer_names_head")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
