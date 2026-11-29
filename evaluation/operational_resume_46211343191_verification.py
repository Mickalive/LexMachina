#!/usr/bin/env python3
"""Persist audit-readiness verifications for operational-resume run 46211343191."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = "46211343191"
OUT = ROOT / "results/evaluation/operational_resume_46211343191"


def write(name: str, data: dict) -> Path:
    p = OUT / name
    p.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return p


def git_porcelain() -> list[str]:
    return subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "-uall"],
                          capture_output=True, text=True, check=True).stdout.splitlines()


def write_scope(lines: list[str]) -> dict:
    bad: list[str] = []
    for line in lines:
        p = line[3:]
        if p.startswith(("results/audit/", "reports/audit/")):
            bad.append(p)
        elif not p.startswith(("evaluation/", "tests/evaluation/",
                               "results/evaluation/", "reports/evaluation/",
                               "state/evaluation.json")):
            bad.append(p)
    return {"schema": "lex-evaluation-write-scope/1", "lane": "evaluation", "run": RUN,
            "verdict": "SCOPE_CLEAN" if not bad else "SCOPE_VIOLATION",
            "bad_paths": bad, "n_entries": len(lines),
            "classifier_reference": ".github/workflows/core-lane.yml:123-144 (replayed locally; .github not edited)",
            "entries": lines}


def nested_refs() -> dict:
    out: dict[str, dict] = {}
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        refs = data.get("evidence_refs") or []
        missing = [r for r in refs if not (ROOT / r).is_file()]
        out[rel] = {"n_refs": len(refs), "unresolved": missing,
                    "verdict": "NESTED_REFS_RESOLVED" if not missing else "UNRESOLVED_REFS"}
    return {"schema": "lex-evaluation-nested-refs/1", "run": RUN, "files": out,
            "verdict": "NESTED_REFS_RESOLVED" if all(
                v["verdict"] == "NESTED_REFS_RESOLVED" for v in out.values())
            else "UNRESOLVED_REFS"}


def snapshot_integrity() -> dict:
    def rev(*args: str, cwd: Path = ROOT) -> str:
        return subprocess.run(["git", "-C", str(cwd), "rev-parse", *args],
                              capture_output=True, text=True, check=True).stdout.strip()
    head = rev("HEAD")
    team = rev("origin/cycle/core/evaluation/46211184448/team")
    product_head = rev("HEAD", cwd=Path("/tmp/lex_accepted/product"))
    return {
        "schema": "lex-evaluation-snapshot-integrity/1", "run": RUN,
        "snapshot_head": head, "resumed_team_ref": team,
        "head_equals_resumed_snapshot": head == team,
        "product_head": product_head,
        "product_head_expected": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
        "head_commit_subject": subprocess.run(
            ["git", "-C", str(ROOT), "log", "-1", "--format=%s"],
            capture_output=True, text=True, check=True).stdout.strip(),
        "verdict": "SNAPSHOT_PRESERVED" if (head == team and
                   product_head == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
                   else "SNAPSHOT_DRIFT",
    }


def targeted_tests() -> dict:
    cmd = [sys.executable, "-m", "unittest",
           "tests.evaluation.test_operational_resume_46211343191", "-v"]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return {"schema": "lex-evaluation-targeted-tests/1", "run": RUN,
            "command": " ".join(cmd), "exit_code": p.returncode,
            "verdict": "TARGETED_TESTS_PASS" if p.returncode == 0 else "TARGETED_TESTS_FAIL",
            "stdout_tail": p.stdout.splitlines()[-6:],
            "stderr_tail": p.stderr.splitlines()[-6:]}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    lines = git_porcelain()
    ws = write_scope(lines)
    nr = nested_refs()
    si = snapshot_integrity()
    tt = targeted_tests()
    paths = [write("write_scope_46211343191.json", ws),
             write("nested_refs_46211343191.json", nr),
             write("snapshot_integrity_46211343191.json", si),
             write("targeted_tests_46211343191.json", tt)]
    print(json.dumps({
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "write_scope": ws["verdict"], "nested_refs": nr["verdict"],
        "snapshot": si["verdict"], "targeted_tests": tt["verdict"],
        "records": [str(p.relative_to(ROOT)) for p in paths]},
        indent=2))
    sys.exit(0 if (ws["verdict"], nr["verdict"], si["verdict"], tt["verdict"]) ==
             ("SCOPE_CLEAN", "NESTED_REFS_RESOLVED", "SNAPSHOT_PRESERVED",
              "TARGETED_TESTS_PASS") else 1)
