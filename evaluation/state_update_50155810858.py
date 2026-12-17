#!/usr/bin/env python3
"""State update for evaluation operational resume 50155810858.

Appends only this run's artifacts to both state files, advances
proposed_run_id/github_run, records the operational-resume block, and does NOT
advance accepted_run_id (48875118218 disclosure stands). Asserts after writing:
refs resolve, counts match, posture false. Writes
results/evaluation/operational_resume_50155810858/state_integrity_post_update.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50155810858

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50155810858_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50155810858_FREEZE_V1.json",
    "evaluation/operational_resume_50155810858.py",
    "tests/evaluation/test_operational_resume_50155810858.py",
    "results/evaluation/operational_resume_50155810858/verification.json",
    "results/evaluation/operational_resume_50155810858/verification_replication.json",
    "evaluation/run_reused_multiling_prov_tests_50155810858.py",
    "results/evaluation/orchestration/50155810858_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/50155810858_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/50155810858_fast_mvp_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/50155810858_local_reexec.json",
    "reports/evaluation/OPERATIONAL_RESUME_50155810858_AUDIT_READY.md",
    "evaluation/state_update_50155810858.py",
    "results/evaluation/operational_resume_50155810858/state_integrity_post_update.json",
]

NEXT = (
    "Operational resume 50155810858 verified the 50155556784 snapshot (zero durable "
    "delta: snapshot HEAD 84ad0cee == origin/lab/evaluation, no audit ref; rc67/rc78-"
    "before-any-write are snapshot-equivalent and job logs are unavailable to the "
    "producer) and confirmed cycle 48875118218 audit-ready without re-running it. "
    "Current-mount precondition under frozen definitions: P1 LANDED, P2 false "
    "(server/served 3<4, deficit 1, despite 52 post-repair bundles - set relation, "
    "never totals), P3 false (packet 39319405429: 0 scored counter candidates). "
    "Item-(2) disposition NOT_YET_DISCRIMINATING. RECOMMENDATION PIVOT_WITHIN_MISSION "
    "(loop-break): director must (a) accept Product's 4+1 family definition and drop "
    "the multilingual family claim (FR/DE/IT coverage via the frozen 24-cell retrieval "
    "cache), or (b) commission one de/fr/it population carrying scored counter "
    "candidates, or (c) Product regenerates the missing server/served bundle AND a "
    "3-language counter population. Further same-question resumes will rc67-loop. "
    "accepted_run_id remains 40258497460 (not advanced; 48875118218 disclosure stands); "
    "this run PENDING_INDEPENDENT_AUDIT, accepted_as_evidence=false; "
    "continue_recommended=false; packet_admitted=false; machine_gate_ready=false; "
    "human_gate_ready=false; owner_decision_required=false. No 174k benchmark, no "
    "network calls by the instrument, no frozen edit, standing falsification not re-run."
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    verification = json.loads(
        (REPO / "results/evaluation/operational_resume_50155810858/verification.json")
        .read_text(encoding="utf-8"))
    block = {
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": 50155556784,
        "snapshot_head": verification["H1_snapshot_git_facts"]["head"],
        "verdict": verification["verdict"],
        "verification_sha256": sha(REPO / "results/evaluation/operational_resume_50155810858/verification.json"),
        "orchestration_diagnosis": verification["orchestration_diagnosis"]["statement"],
        "item2_disposition_current_mount": verification["H4_precondition_on_current_mount"]["item2_disposition"],
        "preconditions_current_mount": verification["H4_precondition_on_current_mount"]["preconditions"],
        "deficit_roles": verification["H4_precondition_on_current_mount"]["set_relation"]["deficit_roles"],
        "post_repair_inventory_roles": verification["H4_precondition_on_current_mount"]["post_repair_inventory"]["roles"],
        "packet_scored_candidates": verification["H4_precondition_on_current_mount"]["packet_of_record"]["n_scored_counter_candidates_total"],
        "mount_head": verification["H4_precondition_on_current_mount"]["mount_head"],
        "reused_tests_totals": {"n_passed": 104, "n_failed": 3, "n_skipped": 0, "n_unsupported": 16,
                                "note": "shim upper bound; 3 pre-existing mount-pin/state-pointer failures disclosed in report"},
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
    }
    integrity = {"schema": "lex-evaluation-state-integrity-post-update/1",
                 "run_id": str(RUN), "files": {}}
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        p = REPO / rel
        # preserve prior formatting convention: json indent=2 as committed
        d = json.loads(p.read_text(encoding="utf-8"))
        d["prior_next_recommendation_before_50155810858"] = d.get("next_recommendation")
        refs = d.get("evidence_refs") or []
        for r in NEW_REFS:
            if r not in refs:
                refs.append(r)
        d["evidence_refs"] = refs
        d["evidence_refs_n"] = len(refs)
        d["accepted_run_id"] = 40258497460
        d["proposed_run_id"] = RUN
        d["github_run"] = RUN
        d["resumed_run_id"] = 50155556784
        d["operational_resume_of"] = 50155556784
        d["operational_resume_50155810858"] = block
        d["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
        d["continue_recommended"] = False
        d["packet_admitted"] = False
        d["machine_gate_ready"] = False
        d["human_gate_ready"] = False
        d["owner_decision_required"] = False
        d["next_recommendation"] = NEXT
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        integrity["files"][rel] = {"n_refs": len(refs)}
    # post-write assertions (integrity file itself pre-declared in NEW_REFS)
    out = REPO / "results/evaluation/operational_resume_50155810858/state_integrity_post_update.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    checks = []
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = json.loads((REPO / rel).read_text(encoding="utf-8"))
        refs = d["evidence_refs"]
        # integrity file may not exist on first pass for its own ref check;
        # create placeholder before asserting.
        if not out.is_file():
            out.write_text("{}\n", encoding="utf-8")
        missing = [r for r in refs if not (REPO / r).is_file()]
        ok = (d["evidence_refs_n"] == len(refs) and missing == []
              and len(refs) == len(set(refs)) and d["direction_version"] == 68
              and d["cycle_status"] != "INITIALIZED"
              and d["packet_admitted"] is False and d["human_gate_ready"] is False
              and d["machine_gate_ready"] is False and d["owner_decision_required"] is False)
        checks.append({"file": rel, "all_pass": ok, "n_refs": len(refs), "missing": missing})
        integrity["files"][rel].update({"all_pass": ok, "missing": missing})
    integrity["all_pass"] = all(c["all_pass"] for c in checks)
    integrity["checks"] = checks
    out.write_text(json.dumps(integrity, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrity_all_pass": integrity["all_pass"],
                      "files": integrity["files"]}, indent=1))
    return 0 if integrity["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
