#!/usr/bin/env python3
"""Additive state update for operational-resume run 48800155537.

Never deletes or rewrites historical keys. The same payload is written to
``state/evaluation.json`` (workflow-canonical) and the legacy mirror
``evaluation/state/evaluation.json`` so both trees agree.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_ID = 48800155537
RESUME_OF = 48799200550
VERIFIED_PRODUCER = 48782612654

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_48800155537_HYPOTHESIS_V1.json",
    "evaluation/operational_resume_48800155537.py",
    "evaluation/state_update_48800155537.py",
    "tests/evaluation/test_operational_resume_48800155537.py",
    "results/evaluation/operational_resume_48800155537/verification.json",
    "results/evaluation/orchestration/48800155537_prior_run_48799200550_raw.json",
    "results/evaluation/orchestration/48800155537_prior_run_48799200550_diagnosis.json",
    "reports/evaluation/OPERATIONAL_RESUME_48799200550_48800155537.md",
]

NEXT = (
    "CURRENT RUN 48800155537 (operational resume of failed run 48799200550, "
    "direction v68): the failed run's team job exited at the 'Run lane cycle' "
    "step after 241 s (14:09:39-14:13:40Z); 'Validate active MVP producer "
    "state' and 'Enforce lane write scope' were skipped, audit/integrate were "
    "skipped, and the persisted team snapshot equals the resume base "
    "01c87d65 (no committed delta) and lab/evaluation. No evaluation work was "
    "lost; the exact wrapper child exit code is UNRESOLVED because the GitHub "
    "job-logs endpoint returned 403 (admin required), so no cause is asserted "
    "beyond AGENT_STEP_FAILURE_BEFORE_DURABLE_WRITE. The resume independently "
    "replayed the committed 24-cell cache and REPRODUCED the latest complete "
    "producer finding 48782612654 (commit ad1106d82, NOT accepted, PENDING): "
    "the frozen union known-counter gate passes 4/4 while the "
    "per-query-language counter leg is satisfied for 1/4 questions; the "
    "per-language testable counts are fr 2/4, de 4/4, it 1/4; 16/28 known "
    "counter ids are reachable in no language and 0/28 in all three. "
    "ADJUDICATION: the open recommendation to re-freeze with a per-language "
    "counter gate PLUS explicit language scope is NOT CONSTRUCTIBLE on this "
    "population, because every known_counter_id lacks a language field and the "
    "per-language legs are uneven. Option (a) is required: Product must supply "
    "per-language known counter authorities (or the benchmark must freeze NEW "
    "per-language authority sets) before a per-language counter gate can be "
    "scored. Do not relabel the union as a per-language gate. Frozen v49 is "
    "untouched; no product reranker, absolute recall, label-soundness or serve "
    "verdict is claimed. Next discriminating evaluation work is blocked on "
    "those new authorities, so continue_recommended stays false."
)


def build(current: dict) -> dict:
    d = dict(current)
    prev = d.get("next_recommendation")
    d["prior_next_recommendation_before_48800155537"] = prev
    d["prior_resumed_run_id_before_48800155537"] = d.get("resumed_run_id")
    d["prior_operational_resume_of_before_48800155537"] = d.get("operational_resume_of")
    d["lane"] = "evaluation"
    d["direction_version"] = 68
    d["github_run"] = RUN_ID
    d["proposed_run_id"] = RUN_ID
    d["cycle_status"] = "COMPLETE"
    d["audit_status"] = "AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    d["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    d["continue_recommended"] = False
    d["human_gate_ready"] = False
    d["owner_decision_required"] = False
    d["operational_resume_of"] = RESUME_OF
    d["resumed_run_id"] = RESUME_OF
    d["latest_verified_producer_cycle"] = VERIFIED_PRODUCER
    d["latest_verified_producer_status"] = "REPRODUCED_NOT_ACCEPTED"
    d["verification_verdict_48800155537"] = (
        "PRIOR_FINDING_REPRODUCED_PER_LANGUAGE_GATE_NOT_CONSTRUCTIBLE")
    d["diagnosis_48799200550"] = {
        "root_cause_class": "AGENT_STEP_FAILURE_BEFORE_DURABLE_WRITE",
        "failed_step": "Run lane cycle",
        "failed_step_seconds": 241.0,
        "skipped_steps": [
            "Validate active MVP producer state",
            "Enforce lane write scope",
            "audit",
            "integrate",
        ],
        "persist_step": "success",
        "persisted_snapshot": "01c87d65e8dbbc28f8160469cf94f8db99e1a322",
        "resume_base": "01c87d65e8dbbc28f8160469cf94f8db99e1a322",
        "no_committed_delta": True,
        "valid_work_lost": False,
        "wrapper_child_exit_code": "UNRESOLVED",
        "wrapper_child_exit_code_reason": (
            "job-logs endpoint 403 (admin required); no cause inferred"),
        "audit_gate_produced": False,
    }
    d["verification_48800155537"] = {
        "artifact": "results/evaluation/operational_resume_48800155537/verification.json",
        "artifact_sha256": "COMPUTED_AT_WRITE",
        "verdict": (
            "PRIOR_FINDING_REPRODUCED_PER_LANGUAGE_GATE_NOT_CONSTRUCTIBLE"),
        "falsification_proven": True,
        "controls_all_hold": True,
        "network_calls": 0,
        "union_counter_gate_passed_questions": 4,
        "n_questions": 4,
        "per_language_counter_testable_questions": {"fr": 2, "de": 4, "it": 1},
        "per_language_counter_present_total": {"fr": 4, "de": 8, "it": 1},
        "n_known_counter_ids_total": 28,
        "n_known_counter_ids_present_in_zero_languages": 16,
        "n_known_counter_ids_present_in_all_three_languages": 0,
        "n_questions_language_valid_counter_channel": 1,
        "per_language_gate_constructible": False,
        "claim_ceiling": (
            "offline reproduction plus testability adjudication; no product "
            "reranker, absolute recall, label soundness, frozen edit or serve "
            "verdict"),
    }
    refs = list(d.get("evidence_refs") or [])
    for ref in NEW_REFS:
        if ref not in refs:
            refs.append(ref)
    d["evidence_refs"] = refs
    d["evidence_refs_n"] = len(refs)
    d["state_updated_at_utc"] = (
        datetime.now(timezone.utc).replace(microsecond=0)
        .isoformat().replace("+00:00", "Z"))
    d["next_recommendation"] = NEXT
    d["reuse_first_48800155537"] = (
        "reused evaluation.retrieval_gate.frozen/gates/run_retrieval_benchmark; "
        "replayed the committed 24-cell cache offline; no new live bench, no "
        "product import, no frozen edit")
    d["network_calls_this_resume_48800155537"] = 0
    return d


def main() -> int:
    paths = [REPO_ROOT / "state/evaluation.json",
             REPO_ROOT / "evaluation/state/evaluation.json"]
    art = REPO_ROOT / (
        "results/evaluation/operational_resume_48800155537/verification.json")
    art_sha = None
    if art.exists():
        import hashlib
        art_sha = hashlib.sha256(art.read_bytes()).hexdigest()
    # The two trees have different histories (113 vs 84 keys at this base).
    # Apply the additive update to EACH independently; never overwrite one
    # tree with the other.
    for p in paths:
        current = json.loads(p.read_text(encoding="utf-8"))
        updated = build(current)
        if art_sha:
            updated["verification_48800155537"]["artifact_sha256"] = art_sha
        p.write_text(
            json.dumps(updated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
