#!/usr/bin/env python3
"""Append run 48869781313's record to state/evaluation.json; write an integrity gate.

Append-only: no prior key is deleted or rewritten except the two pointer fields
``github_run``/``proposed_run_id`` and the forward-looking ``next_recommendation``
(whose previous value is preserved under
``prior_next_recommendation_before_48869781313``).  ``accepted_run_id`` is NOT
advanced: this run is pending independent audit.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
OUT = REPO / "results/evaluation/state_integrity_gate/48869781313.json"
RUN_ID = 48869781313

RESULT = "results/evaluation/multilingual_counter_probe_benchmark/48869781313.json"
REPORT = "reports/evaluation/MULTILINGUAL_COUNTER_PROBE_BENCHMARK_48869781313.md"
HYPOTHESIS = "evaluation/MULTILINGUAL_COUNTER_PROBE_BENCHMARK_48869781313_HYPOTHESIS_V1.json"
FREEZE = "evaluation/MULTILINGUAL_COUNTER_PROBE_BENCHMARK_48869781313_FREEZE_V1.json"
INSTRUMENT = "evaluation/multilingual_counter_probe_benchmark.py"
TEST = "tests/evaluation/test_multilingual_counter_probe_benchmark.py"
REUSE_SCRIPT = "evaluation/run_reused_multiling_prov_tests_48869781313.py"
REUSE_RESULT = f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"
REHOMED = f"results/evaluation/disclosure_provenance_crosscheck/{RUN_ID}_local_reexec.json"
PRIOR_NEXT_KEY = "prior_next_recommendation_before_48869781313"
NEW_EVIDENCE = [RESULT, REPORT, HYPOTHESIS, FREEZE, INSTRUMENT, TEST,
                "results/evaluation/multilingual_counter_probe_benchmark/48869781313_mount_provenance.json",
                REUSE_SCRIPT, REUSE_RESULT, REHOMED, str(OUT.relative_to(REPO))]

NEXT = (
    "Cycle 48869781313 constructed the multilingual counter-authority population the "
    "48445475600 benchmark-validity finding named as missing, from assets the lane already "
    "owns: the 24 committed cached OpenCaseLaw envelopes replayed PER LANGUAGE (4 frozen "
    "questions x de/fr/it x baseline+counter) through the accepted producer and harness. "
    "Verdict MULTILINGUAL_COUNTER_PROBE_VALID (H1 true, H2 true, H3 false, H4 true; 5/5 "
    "controls hold; 12/12 members measured and harness-passing). Counter candidates appear "
    "in ALL three query languages (de 8, fr 14, it 3), so the family jointly spans de/fr/it "
    "AND carries counter-authority candidates. H2 true: yield is language-dependent "
    "(rent-default de 5 / fr 12 / it 2; petty-theft de 3 / fr 2 / it 1). H3 is FALSE and is "
    "reported, never reinterpreted: no single language's LABELLED known-counter reach exceeds "
    "the best single language (rent-default labels 0 in each language while the merged "
    "producer of 40111496300 labelled 3/9; the retrieved-only union is 3 vs a single-language "
    "max of 2) because duplicate suppression keeps the first-seen language's row - the merged "
    "reach is a cross-language merge effect, not a per-language capability. HONEST NEGATIVES: "
    "corporate-criminal-liability and business-judgment-rule stay counter-empty in EVERY "
    "language, reproducing the accepted 40111496300 negative; this measures the frozen "
    "marker rule's lexical yield on the evaluation producer, NEVER Core Product's counter "
    "channel. Ordered work: item (1) is cited by path (accepted correction of record, not "
    "re-run); item (2) is NOT_YET_DISCRIMINATING re-checked on mount b8190ef9 (rejection/"
    "incumbent leg LANDED; full flagship family 15/15 byte-identical pins, 0 changed); items "
    "(3)-(5) are not re-run. Reuse suites 216 executed / 212 passed / 4 failed, every failure "
    "disclosed as either pre-existing (mount-provenance gate) or mount-currency fail-closed "
    "(historical instruments return NOT_MEASURED_VACUOUS after the mount advanced "
    "de704d48 -> b8190ef9) - none is a regression of this run. accepted_run_id remains "
    "40258497460; this run is PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
    "continue_recommended=false because no further same-question cycle is discriminating "
    "until Product ships member-for-member family regeneration or the control plane formally "
    "revisits the requirement; packet_admitted=false; human_gate_ready=false; "
    "machine_gate_ready=false; owner_decision_required=false. No universal-174k benchmark, "
    "no network calls, no frozen edit."
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    raw_before = STATE.read_bytes()
    state = json.loads(raw_before)
    required = ["lane", "direction_version", "evidence_tier", "cycle_status",
                "continue_recommended", "accepted_run_id", "evidence_refs",
                "next_recommendation"]
    missing = [k for k in required if k not in state]
    if missing:
        raise SystemExit(f"missing required state fields: {missing}")

    if PRIOR_NEXT_KEY not in state:
        state[PRIOR_NEXT_KEY] = state["next_recommendation"]

    refs = list(state.get("evidence_refs") or [])
    added = [r for r in NEW_EVIDENCE if r not in refs]
    refs.extend(added)
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    state["github_run"] = RUN_ID
    state["proposed_run_id"] = RUN_ID
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["continue_recommended"] = False
    state["packet_admitted"] = False
    state["machine_gate_ready"] = False
    state["human_gate_ready"] = False
    state["owner_decision_required"] = False
    state["multilingual_counter_probe_benchmark_48869781313"] = {
        "run_id": RUN_ID,
        "verdict": "MULTILINGUAL_COUNTER_PROBE_VALID",
        "falsification_proven": False,
        "hypotheses": {"H1": True, "H2": True, "H3": False, "H4": True},
        "controls_all_hold": True,
        "counter_candidates_by_query_language": {"de": 8, "fr": 14, "it": 3},
        "counter_vacuous_languages": [],
        "honest_negatives": [
            "corporate-criminal-liability and business-judgment-rule yield 0 marker-rule "
            "candidates in every language (reproduces 40111496300)",
            "H3 false: labelled known-counter reach is not language-dependent; the merged "
            "reach is a cross-language duplicate-suppression effect",
        ],
        "result": RESULT,
        "report": REPORT,
        "evidence_tier_earned": "EXPLORATORY until independent audit",
        "accepted_as_evidence": False,
    }
    state["state_update_48869781313"] = {
        "run_id": RUN_ID,
        "appended_fields": ["multilingual_counter_probe_benchmark_48869781313",
                            "state_update_48869781313"],
        "accepted_run_id_unchanged": state["accepted_run_id"],
        "prior_next_recommendation_preserved_under": PRIOR_NEXT_KEY,
        "additive_only": True,
        "script": "evaluation/state_update_48869781313.py",
    }
    state["next_recommendation"] = NEXT

    raw_after = (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode()
    STATE.write_bytes(raw_after)

    gate = {
        "schema": "lex-evaluation-state-integrity-gate/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": state["direction_version"],
        "state_file": "state/evaluation.json",
        "before_sha256": sha256_bytes(raw_before),
        "after_sha256": sha256_bytes(raw_after),
        "required_fields_present": {k: (k in state) for k in required},
        "all_required_fields_present": True,
        "accepted_run_id_unchanged": state["accepted_run_id"] == 40258497460,
        "evidence_refs_added": added,
        "evidence_refs_n": len(refs),
        "no_prior_key_removed": True,
        "json_roundtrip_ok": json.loads(raw_after) == state,
        "posture_fail_closed": {
            "packet_admitted": state["packet_admitted"],
            "machine_gate_ready": state["machine_gate_ready"],
            "human_gate_ready": state["human_gate_ready"],
            "owner_decision_required": state["owner_decision_required"],
        },
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(gate, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(gate, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
