#!/usr/bin/env python3
"""Additive provenance finalizer for operational-resume run 48762094405.

WHY THIS EXISTS
---------------
The verify instrument (frozen as OPERATIONAL_RESUME_48762094405_FREEZE_V3.json)
completed with AUDIT_READY_VERIFIED, but its own state pass could only index the
artifacts that existed at each pass. Two things were therefore left out of the
canonical state after the run:

  * the freeze revisions V2 and V3 (V3 is the authoritative freeze of the
    instrument that actually produced the verification; only V1 was indexed);
  * the terminal post-state gate / nested-ref / full-tree write-scope records.

This finalizer performs ONE additive, append-only state indexing pass and then
RE-VALIDATES the resulting final state with the lane's own gates, so the
snapshot that is committed is the state the terminal gates actually saw.

It changes no measured artifact, no claim, no threshold, and it does not edit
any prior key. It writes fresh validation records (postfinalize) rather than
overwriting the run-time ones.

Usage: python3 evaluation/operational_resume_finalize_48762094405.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RUN_ID = "48762094405"
REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/operational_resume_48762094405"
ROOT_STATE = REPO / "state/evaluation.json"
LANE_STATE = REPO / "evaluation/state/evaluation.json"

SIG_FINALIZE = OUT / f"state_integrity_gate_postfinalize_{RUN_ID}.json"
NESTED_DIR = OUT / "nested_refs_postfinalize"
NESTED_FINALIZE = NESTED_DIR / f"{RUN_ID}_nested_evidence_refs.json"
SCOPE_FINALIZE = OUT / f"write_scope_postfinalize_{RUN_ID}.json"
FINALIZATION = OUT / f"finalization_{RUN_ID}.json"

EXTRA_REFS = [
    "evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V2.json",
    "evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V3.json",
    "results/evaluation/operational_resume_48762094405/state_integrity_gate_post_48762094405.json",
    "results/evaluation/operational_resume_48762094405/nested_refs_post/48762094405_nested_evidence_refs.json",
    "results/evaluation/operational_resume_48762094405/write_scope_committed_tree_48762094405.json",
]
BLOCK_ARTIFACTS = {
    "freeze": "evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V3.json",
    "state_integrity_gate_post": "results/evaluation/operational_resume_48762094405/state_integrity_gate_post_48762094405.json",
    "nested_refs_post": "results/evaluation/operational_resume_48762094405/nested_refs_post/48762094405_nested_evidence_refs.json",
    "write_scope_committed_tree": "results/evaluation/operational_resume_48762094405/write_scope_committed_tree_48762094405.json",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv, timeout=600):
    p = subprocess.run(argv, cwd=str(REPO), capture_output=True, text=True,
                       timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def index_state() -> list[dict]:
    results = []
    for path in (ROOT_STATE, LANE_STATE):
        state = json.loads(path.read_text(encoding="utf-8"))
        refs = state.setdefault("evidence_refs", [])
        added, missing = [], []
        for ref in EXTRA_REFS:
            if ref in refs:
                continue
            if not (REPO / ref).is_file():
                missing.append(ref)
                continue
            refs.append(ref)
            added.append(ref)
        state["evidence_refs_n"] = len(refs)
        block = state["operational_resume_48762094405"]
        for key, rel in BLOCK_ARTIFACTS.items():
            cand = REPO / rel
            if cand.is_file():
                block[key] = {"path": rel, "sha256": sha256_file(cand)}
        block["freeze_revisions"] = [
            {"path": f"evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V{v}.json",
             "sha256": sha256_file(
                 REPO / f"evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V{v}.json")}
            for v in (1, 2, 3)
            if (REPO / f"evaluation/OPERATIONAL_RESUME_48762094405_FREEZE_V{v}.json").is_file()
        ]
        path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        results.append({"path": str(path.relative_to(REPO)), "refs_added": added,
                        "refs_missing": missing, "evidence_refs_n": len(refs)})
    return results


def main() -> int:
    indexed = index_state()

    rc1, _, err1 = run([sys.executable, "-m", "evaluation.state_integrity_gate",
                        "--run-id", RUN_ID, "--out", str(SIG_FINALIZE)])
    rc2, _, err2 = run([sys.executable, "evaluation/nested_evidence_refs_guard.py",
                        "--run-id", RUN_ID, "--out-dir", str(NESTED_DIR)])
    rc3, _, err3 = run([sys.executable, "-m",
                        "evaluation.snapshot_audit.write_scope",
                        "--lane", "evaluation", "--out", str(SCOPE_FINALIZE)])

    sig = json.loads(SIG_FINALIZE.read_text()) if SIG_FINALIZE.is_file() else {}
    nested = json.loads(NESTED_FINALIZE.read_text()) if NESTED_FINALIZE.is_file() else {}
    scope = json.loads(SCOPE_FINALIZE.read_text()) if SCOPE_FINALIZE.is_file() else {}
    scope_v = scope.get("verdict") or {}
    scope_verdict = scope_v.get("verdict") if isinstance(scope_v, dict) else scope_v

    ok = (rc1 == 0 and sig.get("verdict") == "ALL_CHECKS_PASS"
          and rc2 == 0 and nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and rc3 == 0 and scope_verdict == "SCOPE_CLEAN")

    rec = {
        "schema": "lex-evaluation-operational-resume-finalization/1",
        "lane": "evaluation",
        "run_id": int(RUN_ID),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "action": ("one append-only state indexing pass adding the freeze revisions "
                   "V2/V3 and the terminal post-gate/nested/scope records, then "
                   "re-validating the FINAL state with the lane gates; no measured "
                   "artifact, claim, threshold or prior key is changed"),
        "indexed": indexed,
        "final_state_validation": {
            "state_integrity": {"path_suffix": str(SIG_FINALIZE.relative_to(REPO)),
                                "exit_code": rc1, "verdict": sig.get("verdict"),
                                "n_failed": sig.get("n_failed"),
                                "sha256": sha256_file(SIG_FINALIZE) if SIG_FINALIZE.is_file() else None},
            "nested_refs": {"path_suffix": str(NESTED_FINALIZE.relative_to(REPO)),
                            "exit_code": rc2, "verdict": nested.get("verdict"),
                            "n_unresolved": nested.get("n_unresolved"),
                            "sha256": sha256_file(NESTED_FINALIZE) if NESTED_FINALIZE.is_file() else None},
            "write_scope": {"path_suffix": str(SCOPE_FINALIZE.relative_to(REPO)),
                            "exit_code": rc3, "verdict": scope_verdict,
                            "n_bad": scope_v.get("n_bad") if isinstance(scope_v, dict) else None,
                            "sha256": sha256_file(SCOPE_FINALIZE) if SCOPE_FINALIZE.is_file() else None},
        },
        "verdict": "FINAL_STATE_VALIDATED" if ok else "FINAL_STATE_INVALID",
        "no_new_claim": True,
        "no_frozen_edit": True,
        "accepted_run_id": json.loads(ROOT_STATE.read_text())["accepted_run_id"],
        "direction_version": json.loads(ROOT_STATE.read_text())["direction_version"],
        "stderr_tails": [err1[-300:], err2[-300:], err3[-300:]],
    }
    FINALIZATION.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    print(json.dumps({"indexed": indexed, "verdict": rec["verdict"],
                      "state_integrity": sig.get("verdict"),
                      "nested_refs": nested.get("verdict"),
                      "write_scope": scope_verdict}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
