#!/usr/bin/env python3
"""Write-scope record for evaluation operational resume run 50229837146.

Reads `git status --porcelain -uall` and `git diff --name-only <snapshot>` and
writes results/evaluation/operational_resume_50226896931/write_scope_50229837146.json.
No network call, no file edit outside this lane namespace.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50229837146
RESUMED = 50226896931
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"
OUT = (REPO / "results/evaluation/operational_resume_50226896931"
       / f"write_scope_{RUN}.json")
ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/",
                    "results/evaluation/", "reports/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json",)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def allowed(path: str) -> bool:
    return path in ALLOWED_EXACT or path.startswith(ALLOWED_PREFIXES)


def main() -> int:
    status_lines = [l for l in git("status", "--porcelain", "-uall").splitlines() if l.strip()]
    modified = sorted(l[3:] for l in status_lines if not l.startswith("??"))
    untracked = sorted(l[3:] for l in status_lines if l.startswith("??"))
    changed_vs_snapshot = sorted(
        l for l in git("diff", "--name-only", SNAPSHOT_HEAD).splitlines() if l.strip())

    violations = sorted(
        set([p for p in modified if not allowed(p)])
        | set([p for p in untracked if not allowed(p)])
        | set([p for p in changed_vs_snapshot if not allowed(p)]))
    tracked_violations = sorted(p for p in changed_vs_snapshot if not allowed(p))
    only_state_twins = (
        changed_vs_snapshot == ["evaluation/state/evaluation.json", "state/evaluation.json"]
        and sorted(modified) == ["evaluation/state/evaluation.json", "state/evaluation.json"])
    github_touched = any(
        p.startswith(".github/") for p in changed_vs_snapshot + modified + untracked)
    tmp_touched = any(p.startswith("/tmp/lex_team") for p in modified + untracked)

    record = {
        "schema": "lex-evaluation-write-scope/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_head": SNAPSHOT_HEAD,
        "command": "git status --porcelain -uall ; git diff --name-only <snapshot_head>",
        "allowed_scope": {
            "prefixes": list(ALLOWED_PREFIXES),
            "exact_files": list(ALLOWED_EXACT),
            "rationale": ("lane write scope per .github/workflows/core-lane.yml 'Enforce lane "
                          "write scope' (evaluation/*, tests/evaluation/*, results/evaluation/*, "
                          "reports/evaluation/*, state/evaluation.json) plus the sanctioned state "
                          "twin evaluation/state/evaluation.json"),
        },
        "n_untracked": len(untracked),
        "n_modified_tracked": len(modified),
        "modified_tracked": modified,
        "untracked_count_note": f"includes every new evaluation-namespaced file created by run {RUN}",
        "violations": violations,
        "tracked_changes_vs_snapshot": changed_vs_snapshot,
        "tracked_violations_vs_snapshot": tracked_violations,
        "only_state_twins_changed_vs_snapshot": only_state_twins,
        "github_workflows_touched": github_touched,
        "tmp_lex_team_touched": tmp_touched,
        "write_scope_check": ("SCOPE_CHECK_PASS" if not violations and not github_touched
                              and not tmp_touched and only_state_twins
                              else "SCOPE_CHECK_FAIL"),
        "exit_code": (0 if not violations and not github_touched and not tmp_touched
                      and only_state_twins else 1),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(record, indent=2))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
