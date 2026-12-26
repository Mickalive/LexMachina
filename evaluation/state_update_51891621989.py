#!/usr/bin/env python3
"""Append-only state update for operational resume run 51891621989.

Records the observable-evidence diagnosis of resumed run 51889945393 (team
snapshot edbb32b2 present; no audit gate/ref/promotion observed; platform logs
unavailable in this environment) without mutating any prior measurement field.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state" / "evaluation.json"
MIRROR = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 51891621989
RESUMED = 51889945393


def main() -> int:
    state = json.loads(STATE.read_text())
    # preserve prior next_recommendation verbatim
    prev_key = f"prior_next_recommendation_before_{RUN}"
    if prev_key not in state:
        state[prev_key] = state.get("next_recommendation")
    state["github_run"] = RUN
    state["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    state["accepted_as_evidence"] = False
    state["continue_recommended"] = False
    state["owner_decision_required"] = False
    state[f"operational_resume_{RUN}"] = {
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_commit": "edbb32b2bace929c68b2ec665cc47907bb0c50a2",
        "status": "AUDIT_READY_PRODUCER_SNAPSHOT",
        "accepted_as_evidence": False,
        "diagnosis": {
            "failure_class": "AUDIT_LEG_NON_PROMOTING_TERMINAL_STATE_UNCONFIRMED_CAUSE_OBSERVABLES_ONLY",
            "observable": [
                "team snapshot ref exists for 51889945393 (edbb32b2)",
                "no audit ref for 51889945393",
                "no CYCLE_51889945393_GATE.json / report",
                "origin/lab/evaluation not promoted (still ad2568e6)",
                "this run dispatched as operational resume from the team snapshot",
            ],
            "platform_logs_available": False,
            "platform_logs_unavailable_reason": "GitHub API 403 rate limit (unauthenticated); no GH_TOKEN/GITHUB_TOKEN; gh not authenticated",
            "consistent_prior_pattern_unconfirmed": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED (runs 51879788899, 51886336530)",
        },
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_RERUN",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_rerun_no_frozen_edit": "CONFIRMED",
        },
        "claim_ceiling": "Operational-resume diagnosis bounded to observable git/filesystem evidence (platform logs unavailable). No product measurement, no bar movement, no serve verdict, no acceptance.",
    }
    state["next_recommendation"] = (
        "Do not re-dispatch this same-question cycle unless Core Product lands the "
        "rejection/incumbent leg and regenerates the full flagship family "
        "(P2_full_flagship_family_regenerated AND P3_packet_of_record_non_vacuous on a named "
        "post-landing mount), or the director resolves the standing PIVOT_WITHIN_MISSION choice. "
        "If the independent audit returns gate=PASS with safe_to_integrate=true for the "
        "51889945393/51891621989 producer snapshot, integrate only; no new measurement. "
        "If audit returns REVISE, repair only the cited defect. Preserve the quarantined "
        "producer-minted audit pair as non-citable."
    )
    # evidence refs: append this run's artifacts if missing
    for ref in [
        "results/evaluation/operational_resume/51891621989.json",
        "reports/evaluation/OPERATIONAL_RESUME_51889945393_AUDIT_READY.md",
        "results/evaluation/orchestration/51891621989_preflight_live.json",
        "results/evaluation/orchestration/51891621989_preflight_final.json",
        "results/evaluation/state_integrity_gate/51891621989_prestate.json",
        "results/evaluation/state_integrity_gate/51891621989.json",
        "tests/evaluation/test_operational_resume_51891621989.py",
        "evaluation/state_update_51891621989.py",
    ]:
        if ref not in state["evidence_refs"]:
            state["evidence_refs"].append(ref)
    state["evidence_refs_n"] = len(state["evidence_refs"])
    out = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    STATE.write_text(out)
    MIRROR.parent.mkdir(parents=True, exist_ok=True)
    MIRROR.write_text(out)
    print("ok", RUN)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
