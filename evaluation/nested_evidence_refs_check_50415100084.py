#!/usr/bin/env python3
"""FULL nested-evidence-refs resolution for operational-resume run 50415100084.

Resolves EVERY state.evidence_refs entry against the working tree and records
all missing entries (honest negative, never hidden). No sampling.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50415100084"
RESUMED = "50413358031"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["pre", "post", "final"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    state_path = REPO / "state/evaluation.json"
    raw = state_path.read_bytes()
    twin_raw = (REPO / "evaluation/state/evaluation.json").read_bytes()
    state = json.loads(raw)
    refs = state.get("evidence_refs") or []
    missing = [r for r in refs if not (REPO / str(r)).is_file()]
    rec = {
        "schema": "lex-evaluation-nested-evidence-refs/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "phase": args.phase,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "state_sha256": hashlib.sha256(raw).hexdigest(),
        "state_twins_byte_identical": raw == twin_raw,
        "evidence_refs_n": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "evidence_refs_n_matches_len": state.get("evidence_refs_n") == len(refs),
        "n_checked": len(refs),
        "n_missing": len(missing),
        "missing": missing,
        "ok": (not missing and state.get("evidence_refs_n") == len(refs)
               and raw == twin_raw),
        "scope": "FULL evidence_refs list (not a sample)",
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ["phase", "n_checked", "n_missing", "ok",
                                          "evidence_refs_n_matches_len",
                                          "state_twins_byte_identical"]}, indent=1))
    return 0 if rec["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
