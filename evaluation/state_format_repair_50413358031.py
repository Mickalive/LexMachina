#!/usr/bin/env python3
"""Remediate D1: restore the 2-space indentation convention of the state twins.

The 50411380702 snapshot re-serialized state/evaluation.json and its twin with
1-space indentation (12,591 -> 12,658 lines; parsed content additive only).
This script re-serializes the SAME parsed JSON content with indent=2, proving
canonical-content preservation before writing, and records the repair.

It does not change any parsed value: canonical (sorted-keys compact) digest
before == after is enforced as a hard precondition.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50413358031"
RESUMED = "50411380702"
SNAP_PARENT = "e9b1432f59e7a385be1a8314c0638243e57a1347"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
OUT = (REPO / ("results/evaluation/operational_resume_" + RESUMED)
       / f"state_format_repair_{RUN}.json")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canon(b: bytes) -> str:
    return sha(json.dumps(json.loads(b), ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode("utf-8"))


def main() -> int:
    raw = STATE.read_bytes()
    if raw != TWIN.read_bytes():
        raise SystemExit("state twins differ before format repair")
    before_sha = sha(raw)
    before_canon = canon(raw)
    obj = json.loads(raw)
    new = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    after_canon = canon(new)
    if before_canon != after_canon:
        raise SystemExit("FORMAT REPAIR WOULD CHANGE PARSED CONTENT - ABORT")
    # prove no key/value change at parsed level
    if json.loads(new) != obj:
        raise SystemExit("parsed inequality after re-serialization - ABORT")
    if new == raw:
        raise SystemExit("state already at 2-space convention - nothing to do")
    STATE.write_bytes(new)
    TWIN.write_bytes(new)

    parent_raw = subprocess.check_output(
        ["git", "show", f"{SNAP_PARENT}:state/evaluation.json"], cwd=REPO)
    numstat = subprocess.run(
        ["git", "diff", "--numstat", SNAP_PARENT, "--", "state/evaluation.json"],
        cwd=REPO, capture_output=True, text=True).stdout.strip()
    rec = {
        "schema": "lex-evaluation-state-format-repair/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "defect": "D1_STATE_WHOLE_FILE_RESERIALIZED",
        "action": "re-serialize state twins with indent=2 preserving parsed JSON exactly",
        "before_bytes_sha256": before_sha,
        "after_bytes_sha256": sha(new),
        "before_canonical_sha256": before_canon,
        "after_canonical_sha256": after_canon,
        "canonical_content_preserved": before_canon == after_canon,
        "parsed_equality": True,
        "before_indent": 1,
        "after_indent": 2,
        "before_lines": len(raw.splitlines()),
        "after_lines": len(new.splitlines()),
        "parent_bytes_sha256": sha(parent_raw),
        "parent_lines": len(parent_raw.splitlines()),
        "diff_vs_parent_numstat_after_repair": numstat,
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "twin_sha256": sha(TWIN.read_bytes()),
        "claim_ceiling": "Formatting-only repair; no parsed value changed, no claim changed.",
    }
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ["before_bytes_sha256", "after_bytes_sha256",
                                          "canonical_content_preserved", "before_lines",
                                          "after_lines", "diff_vs_parent_numstat_after_repair",
                                          "twins_byte_identical"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
