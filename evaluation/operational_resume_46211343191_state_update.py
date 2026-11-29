#!/usr/bin/env python3
"""Additive state hygiene for operational-resume run 46211343191.

Preserves every existing key and evidence ref in both state files, advances the
accepted pointer to the last cycle that satisfies BOTH halves of requirement 4,
and records this run as proposed / pending independent audit.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "46211343191"
NEW_ACCEPTED = 40265377500
OLD_ACCEPTED = 40258497460

ROOT_STATE = ROOT / "state/evaluation.json"
LANE_STATE = ROOT / "evaluation/state/evaluation.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, data: dict) -> None:
    # Preserve the historical key order/formatting; only changed scalars and
    # appended keys/refs may appear in the diff.
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
                    encoding="utf-8")


NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json",
    "evaluation/operational_resume_46211343191.py",
    "results/evaluation/operational_resume_46211343191/diagnosis_46211184448.json",
    "results/evaluation/operational_resume_46211343191/run_46211343191.json",
    "results/evaluation/operational_resume_46211343191/state_integrity_gate_before_46211343191.json",
    "reports/evaluation/OPERATIONAL_RESUME_46211343191.md",
    "tests/evaluation/test_operational_resume_46211343191.py",
]


def additive_update(path: Path) -> dict:
    state = load(path)
    keys_before = set(state)
    refs_before = list(state.get("evidence_refs") or [])
    keys_before_n = len(keys_before)
    refs_before_n = len(refs_before)

    state["accepted_run_id"] = NEW_ACCEPTED
    state["proposed_run_id"] = int(RUN_ID)
    state["github_run"] = int(RUN_ID)
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["pending_independent_audit"] = True
    state["direction_version"] = 68
    state["cycle_status"] = "COMPLETE"
    state["continue_recommended"] = False
    state["human_gate_ready"] = False
    state["machine_gate_ready"] = False
    state["owner_decision_required"] = False

    state["accepted_run_id_advance_46211343191"] = {
        "schema": "lex-evaluation-accepted-run-advance/1",
        "from": OLD_ACCEPTED,
        "to": NEW_ACCEPTED,
        "direction_version": 68,
        "both_halves_of_requirement_4": {
            "half_i_audit_gate": "results/audit/evaluation/CYCLE_40265377500_GATE.json gate=PASS safe_to_integrate=true required_fixes=[] (in snapshot tree at ea98384e)",
            "half_ii_accept_commit": "ea98384e54d31d2e694c418a1d1ce5769fc6c32f 'accept evaluation cycle 40265377500' is origin/lab/evaluation HEAD (verified via git ls-remote)",
            "not_used": "run 40261335674 has neither a gate file nor an accept commit and is NOT advanced to",
            "surfaces_read": "both halves; neither /tmp/lex_accepted nor results/accepted-state alone",
        },
        "historical_bytes": "no claim-bearing artifact edited; only this additive state update",
    }

    prior = state.get("operational_resumes") or {}
    prior[RUN_ID] = {
        "resumed_run_id": 46211184448,
        "failure_class": "ORCHESTRATION_PRODUCER_ZERO_DELTA",
        "diagnosis": "results/evaluation/operational_resume_46211343191/diagnosis_46211184448.json",
        "measurement": "results/evaluation/operational_resume_46211343191/run_46211343191.json",
        "report": "reports/evaluation/OPERATIONAL_RESUME_46211343191.md",
        "verdict": "SOUND_COUNTER_ROW_PRESENT",
        "item_2": "NOT_YET_DISCRIMINATING (14/15 named-family members)",
    }
    state["operational_resumes"] = prior

    state["operational_resume_46211343191"] = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "run": int(RUN_ID),
        "direction_version": 68,
        "resumed_run_id": 46211184448,
        "base_snapshot_commit": "ea98384e54d31d2e694c418a1d1ce5769fc6c32f",
        "producer_work_preserved": True,
        "failure_class": "ORCHESTRATION_PRODUCER_ZERO_DELTA",
        "failure_summary": "Producer step 6 failed with LEX_ZERO_DELTA_REPAIR (rc 67) after 61s; steps 7 and 9 skipped; snapshot persisted unchanged; audit and integrate skipped; no verdict issued.",
        "hypothesis": {"path": "evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json",
                       "sha256": sha(ROOT / "evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json")},
        "freeze": {"path": "evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json",
                   "sha256": sha(ROOT / "evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json")},
        "result": {"path": "results/evaluation/operational_resume_46211343191/run_46211343191.json",
                   "sha256": sha(ROOT / "results/evaluation/operational_resume_46211343191/run_46211343191.json")},
        "report": {"path": "reports/evaluation/OPERATIONAL_RESUME_46211343191.md",
                   "sha256": sha(ROOT / "reports/evaluation/OPERATIONAL_RESUME_46211343191.md")},
        "verdict": "SOUND_COUNTER_ROW_PRESENT",
        "exit_code": 0,
        "product_head": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
        "product_accepted_cycle": 40284658455,
        "defect_histogram": {},
        "verified_scored_rows": 55,
        "false_rejects": 0,
        "path_scope_residual_cleared": True,
        "sound_row_preserved": True,
        "item_2_status": "NOT_YET_DISCRIMINATING (named frozen family 14/15; product role-level 4+1 claim is a different set)",
        "audit_status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "evidence_tier": "EXPLORATORY",
    }

    for rel in NEW_REFS:
        if not (ROOT / rel).is_file():
            raise SystemExit(f"missing evidence ref: {rel}")
        if rel not in refs_before:
            refs_before.append(rel)
    deduped = list(dict.fromkeys(refs_before))
    state["evidence_refs"] = deduped
    state["evidence_refs_n"] = len(deduped)

    missing_keys = keys_before - set(state)
    if missing_keys:
        raise SystemExit(f"destructive state edit, missing keys: {sorted(missing_keys)}")
    dropped_refs = set(load(path).get("evidence_refs") or []) - set(deduped)
    if dropped_refs:
        raise SystemExit(f"destructive state edit, dropped refs: {sorted(dropped_refs)}")

    write(path, state)
    return {"path": str(path.relative_to(ROOT)), "keys_before": keys_before_n,
            "keys_after": len(state), "refs_before": refs_before_n,
            "refs_after": len(deduped), "no_key_removed": True, "no_ref_removed": True}


if __name__ == "__main__":
    import subprocess

    def from_head(rel: str) -> dict:
        return json.loads(subprocess.run(
            ["git", "-C", str(ROOT), "show", f"HEAD:{rel}"],
            capture_output=True, text=True, check=True).stdout)

    root_before = from_head("state/evaluation.json")
    lane_before = from_head("evaluation/state/evaluation.json")
    a = additive_update(ROOT_STATE)
    b = additive_update(LANE_STATE)
    out = {
        "schema": "lex-evaluation-state-update/46211343191",
        "additive_only": True,
        "root_before": {"keys": len(root_before), "refs": len(root_before.get("evidence_refs") or []),
                        "accepted_run_id": root_before.get("accepted_run_id")},
        "lane_before": {"keys": len(lane_before), "refs": len(lane_before.get("evidence_refs") or []),
                        "accepted_run_id": lane_before.get("accepted_run_id")},
        "root_after": a,
        "lane_after": b,
        "accepted_run_id_after": NEW_ACCEPTED,
        "proposed_run_id_after": RUN_ID,
        "why_no_new_accepted_claim": "run 46211343191 has no independent audit gate; it is operational verification only",
    }
    target = ROOT / "results/evaluation/operational_resume_46211343191/state_update_46211343191.json"
    target.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, sort_keys=True))
