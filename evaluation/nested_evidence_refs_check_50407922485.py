#!/usr/bin/env python3
"""Resolve top-level and nested evidence_refs in state/evaluation.json.

Operational-resume run 50407922485. Factory-wide requirement 38: the resume
guard must resolve NESTED evidence_refs lists, not only the top level. This is
a read-only checker; it emits an artifact under this run's own id and never
edits the state twins or any claim-bearing file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
PATH_RE = re.compile(r"^(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(json|md|py|txt|jsonl|parquet|html)$")


def looks_like_path(value: object) -> bool:
    return isinstance(value, str) and bool(PATH_RE.match(value.strip()))


def walk(node, where: str, nested_lists: list, non_paths: list):
    if isinstance(node, dict):
        for key, val in node.items():
            child = f"{where}.{key}"
            if "evidence_refs" in key.lower() and isinstance(val, list):
                nested_lists.append((child, val))
            walk(val, child, nested_lists, non_paths)
    elif isinstance(node, list):
        for i, val in enumerate(node):
            walk(val, f"{where}[{i}]", nested_lists, non_paths)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default="50407922485")
    ap.add_argument("--out", default="results/evaluation/operational_resume_50407922485/nested_evidence_refs_50407922485_post.json")
    args = ap.parse_args()

    data = json.loads(STATE.read_text(encoding="utf-8"))
    top = data.get("evidence_refs", [])
    top_unresolved = [r for r in top if not (REPO / r).exists()]
    top_result = {
        "n": len(top),
        "n_unique": len(set(top)),
        "duplicates": len(top) - len(set(top)),
        "n_unresolved": len(top_unresolved),
        "unresolved": top_unresolved,
    }

    nested_lists: list = []
    non_paths: list = []
    walk(data, "$", nested_lists, non_paths)
    checked = 0
    unresolved: list = []
    for where, refs in nested_lists:
        for ref in refs:
            if looks_like_path(ref):
                checked += 1
                if not (REPO / ref.strip()).exists():
                    unresolved.append({"where": where, "ref": ref.strip()})
            else:
                non_paths.append({"where": where, "ref": str(ref)[:300]})

    verdict = ("ALL_RESOLVE" if not top_unresolved and not unresolved
               and top_result["duplicates"] == 0 else "RESOLUTION_FAILURE")
    rec = {
        "schema": "lex-evaluation-nested-evidence-refs/1",
        "run_id": args.run_id,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rule": "factory-wide requirement 38: resolve NESTED evidence_refs lists, not only the top level",
        "instrument": "evaluation/nested_evidence_refs_check_50407922485.py",
        "state_sha256": hashlib.sha256(STATE.read_bytes()).hexdigest(),
        "top_level": top_result,
        "nested": {
            "n_lists_seen": len(nested_lists),
            "n_refs_checked": checked,
            "n_unresolved": len(unresolved),
            "unresolved": unresolved,
            "n_non_path_values_ignored": len(non_paths),
            "non_path_values_ignored": non_paths[:80],
        },
        "verdict": verdict,
    }
    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": verdict, "top_n": top_result["n"],
                      "top_unique": top_result["n_unique"],
                      "nested_checked": checked,
                      "unresolved": len(unresolved) + len(top_unresolved),
                      "record": args.out}))
    return 0 if verdict == "ALL_RESOLVE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
