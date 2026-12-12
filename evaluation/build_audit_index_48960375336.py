#!/usr/bin/env python3
"""Build the hash-indexed AUDIT_INDEX for operational-resume run 48960375336.

Re-derivable, single-entry pack for the independent auditor. It never modifies a
claim-bearing artifact; it only hashes files that already exist and records a
claim->artifact map plus the exact reproduction commands.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "48960375336"
RESUMED = "48959602334"
CLAIM_RUN = "48953045494"
OUT = f"results/evaluation/operational_resume_{RUN}"
STATE_ROOT = "state/evaluation.json"
STATE_LANE = "evaluation/state/evaluation.json"
INDEX_REL = f"{OUT}/AUDIT_INDEX_{RUN}.json"
REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_48959602334_AUDIT_READY.md"
FINAL_GATE_REL = f"{OUT}/state_integrity_gate_{RUN}_final.json"
NESTED_FINAL_REL = f"{OUT}/nested_refs_final/{RUN}_nested_evidence_refs.json"

INVENTORY = [
    # ordered inputs / freeze
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
    "evaluation/operational_resume_48959602334.py",
    "evaluation/run_reused_tests_48960375336.py",
    "evaluation/state_update_48960375336.py",
    # diagnosis / provenance
    f"{OUT}/api/run_{RESUMED}_api.json",
    f"{OUT}/api/jobs_{RESUMED}_api.json",
    f"{OUT}/api/run_{CLAIM_RUN}_api.json",
    f"{OUT}/api/jobs_{CLAIM_RUN}_api.json",
    f"{OUT}/snapshot_pins.json",
    f"{OUT}/diagnosis_{RESUMED}.json",
    # deliverable + replay
    f"{OUT}/deliverable_verification_{RUN}.json",
    f"{OUT}/benchmark_replay_comparison_{RUN}.json",
    f"{OUT}/replay/{RUN}_v2_replay.json",
    # pending claim (read-only)
    f"results/evaluation/fast_mvp_map_counter_stability/{CLAIM_RUN}.json",
    f"results/evaluation/fast_mvp_map_counter_stability/{CLAIM_RUN}_v2.json",
    # tests
    f"results/evaluation/orchestration/{RUN}_reused_tests.json",
    f"results/evaluation/orchestration/{RUN}_multiling_prov_shim.json",
    f"results/evaluation/orchestration/{RUN}_fast_mvp_shim.json",
    # gates
    f"{OUT}/state_integrity_gate_{RUN}.json",
    f"{OUT}/nested_evidence_refs/{RUN}_nested_evidence_refs.json",
    # summary / report
    f"{OUT}/summary_{RUN}.json",
    REPORT_REL,
]

CLAIM_TO_ARTIFACT = {
    "diagnosis_confirmed": f"{OUT}/diagnosis_{RESUMED}.json",
    "no_durable_delta_team_pins": f"{OUT}/snapshot_pins.json",
    "deliverable_verified": f"{OUT}/deliverable_verification_{RUN}.json",
    "v2_claim_preserved": f"results/evaluation/fast_mvp_map_counter_stability/{CLAIM_RUN}_v2.json",
    "v1_negative_preserved": f"results/evaluation/fast_mvp_map_counter_stability/{CLAIM_RUN}.json",
    "replay_reproduces": f"{OUT}/benchmark_replay_comparison_{RUN}.json",
    "replay_body": f"{OUT}/replay/{RUN}_v2_replay.json",
    "item_1_present_not_rerun": f"{OUT}/deliverable_verification_{RUN}.json",
    "item_2_not_yet_discriminating_cited": f"{OUT}/deliverable_verification_{RUN}.json",
    "tests_shim_pass": f"results/evaluation/orchestration/{RUN}_reused_tests.json",
    "state_integrity_passed": f"{OUT}/state_integrity_gate_{RUN}.json",
    "nested_refs_resolved": f"{OUT}/nested_evidence_refs/{RUN}_nested_evidence_refs.json",
    "state_and_scope_final": FINAL_GATE_REL,
    "nested_refs_final": NESTED_FINAL_REL,
}

COMMANDS = [
    f"python3 evaluation/operational_resume_{RESUMED}.py",
    "python3 evaluation/run_reused_tests_48960375336.py",
    "python3 evaluation/state_update_48960375336.py",
    f"python3 evaluation/state_integrity_gate.py --run-id {RUN} --out {OUT}/state_integrity_gate_{RUN}_final.json",
    f"python3 evaluation/nested_evidence_refs_guard.py --run-id {RUN} --out-dir {OUT}/nested_refs_final",
    "python3 evaluation/build_audit_index_48960375336.py",
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    t0 = time.time()
    inv = []
    for rel in INVENTORY:
        p = REPO / rel
        inv.append({
            "path": rel, "exists": p.is_file(),
            "sha256": sha256(p) if p.is_file() else None,
            "bytes": p.stat().st_size if p.is_file() else None,
        })
    summary = REPO / OUT / f"summary_{RUN}.json"
    report = REPO / REPORT_REL
    index = {
        "schema": "lex-evaluation-audit-index/1",
        "lane": "evaluation",
        "run_id": int(RUN),
        "resumed_run_id": int(RESUMED),
        "verified_claim_bearing_run": int(CLAIM_RUN),
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "purpose": ("Single-entry, hash-indexed pack for the independent auditor; "
                    "every claim is re-derivable from a committed artifact with a "
                    "named command."),
        "status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "summary_sha256": sha256(summary),
        "report_sha256": sha256(report),
        "claim_to_artifact": CLAIM_TO_ARTIFACT,
        "exact_commands": COMMANDS,
        "audit_pack_build_seconds": round(time.time() - t0, 3),
        "work_quantum_seconds": 2700,
        "under_audit_quantum": True,
        "artifact_inventory": inv,
        "artifact_inventory_all_exist_and_hash": all(r["exists"] for r in inv),
        "excluded_from_inventory": [
            (f"{STATE_ROOT} and {STATE_LANE}: a resume necessarily advances them; "
             "hashing them inside the index would race the state update. Their "
             "pre-resume bytes stay readable at git HEAD 4a84cef1."),
            (f"{INDEX_REL}: self-referential; hash is not embedded."),
            (f"{FINAL_GATE_REL} and {NESTED_FINAL_REL}: written after this index, "
             "referenced by name from state instead of by embedded hash."),
        ],
        "auditor_shortcut": [
            ("1. Re-hash the two verdict files; the v2 body sha256 must equal the "
             "committed body f3d6216f0b97f8486e6534aef85cb9c3d9096c85137e9f2261d70db0c5c5e461."),
            ("2. Import evaluation.fast_mvp_map_counter_stability_v2.evaluate() and "
             "run twice; compare all fields except generated_at_utc/reproducibility."),
            ("3. Run the two gates above; they must be ALL_CHECKS_PASS and "
             "NESTED_REFS_RESOLVED (unshallow the clone first so historical refs "
             "resolve via branch history)."),
            ("4. Confirm accepted_run_id stayed 40258497460 and the producer did "
             "not set accepted_as_evidence=true."),
        ],
        "claim_ceiling": (
            "Operational-resume verification and orchestration diagnosis only. The "
            f"run-{CLAIM_RUN} v2 claim and ceiling are unchanged; no new "
            "measurement, bar movement, frozen edit, serve/admission/human-gate "
            "claim. Only an independent audit may advance accepted_run_id."),
        "final_state_gate": FINAL_GATE_REL,
        "nested_refs_final": NESTED_FINAL_REL,
    }
    p = REPO / INDEX_REL
    p.write_text(json.dumps(index, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                 encoding="utf-8")
    print(json.dumps({"out": INDEX_REL,
                      "all_present": index["artifact_inventory_all_exist_and_hash"],
                      "n": len(inv),
                      "summary_sha256": index["summary_sha256"],
                      "report_sha256": index["report_sha256"]}, indent=2))
    return 0 if index["artifact_inventory_all_exist_and_hash"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
