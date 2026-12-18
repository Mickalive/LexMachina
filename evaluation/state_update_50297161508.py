#!/usr/bin/env python3
"""Additive state pass for operational-resume run 50297161508.

No key or evidence_ref is removed. accepted_run_id, continue_recommended,
cycle_status, direction_version and every posture flag are unchanged. Both
state twins are written from one identical byte string.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
RUN = "50297161508"
SNAP = "50294918476"

NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_50297161508_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50297161508_FREEZE_V1.json",
    "evaluation/item1_claim_recheck_50297161508.py",
    "evaluation/snapshot_verify_50297161508.py",
    "evaluation/state_update_50297161508.py",
    "tests/evaluation/test_operational_resume_50297161508.py",
    "results/evaluation/v68_item2_precondition_gate/50297161508_recheck.json",
    "results/evaluation/operational_resume_50297161508/item1_claim_recheck.json",
    "results/evaluation/operational_resume_50297161508/snapshot_verification.json",
    "results/evaluation/operational_resume_50297161508/diagnosis_50297161508.json",
    "results/evaluation/operational_resume_50297161508/state_validation_50297161508.json",
    "results/evaluation/operational_resume_50297161508/write_scope_50297161508.json",
    "results/evaluation/operational_resume_50297161508/verification_50297161508.json",
    "results/evaluation/operational_resume_50297161508/summary_50297161508.json",
    "results/evaluation/orchestration/50297161508_pytest_shim.json",
    "results/evaluation/orchestration/50297161508_nested_evidence_refs_PRE_FINAL_WRITE.json",
    "results/evaluation/orchestration/50297161508_nested_evidence_refs.json",
    "reports/evaluation/OPERATIONAL_RESUME_50297161508_AUDIT_READY.md",
]


def main() -> int:
    original_bytes = STATE.read_bytes()
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    d = json.loads(original_bytes)
    original_keys = set(d.keys())
    original_refs = list(d.get("evidence_refs", []))

    d[f"prior_next_recommendation_before_{RUN}"] = d.get("next_recommendation")
    d[f"prior_proposed_run_id_before_{RUN}"] = d.get("proposed_run_id")
    d[f"prior_github_run_before_{RUN}"] = d.get("github_run")
    d[f"state_sha256_before_{RUN}"] = original_sha

    d["proposed_run_id"] = RUN
    d["github_run"] = RUN

    d[f"operational_resume_{RUN}"] = {
        "run_id": RUN,
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": "b95f0e93bd7ebe0d835b7890ca7cdf6c2ae0b240",
        "direction_version": 68,
        "verdict": f"SNAPSHOT_{SNAP}_VERIFIED_AUDIT_READY",
        "mode": "OPERATIONAL_RESUME",
        "freeze_first": True,
        "freeze_pair": {
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
            "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        },
        "orchestration_diagnosis": {
            "artifact": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "diagnosed_run_id": SNAP,
            "established": ("audit job 155140991711 failed at step 5 'Independent audit' with exit code 1; "
                            "the committed job-log body names the cause: free-model pool slot selected "
                            "opencode/nemotron-3.5-lightning-free and the provider returned 'Free usage limit "
                            "reached', then 'OpenCode failed without transient/auth signature (rc=1)'. "
                            "Steps 6/7 skipped; no gate; no accept commit; team job succeeded."),
            "evidence_class": "ESTABLISHED from committed authenticated read-only REST captures + job-log body",
            "defect_class": "OPERATIONAL/CONTROL-PLANE (factory-wide requirement 20); not an audit verdict, "
                            "not a product defect, not a human-gate problem",
        },
        "deliverable_status": {
            "item_1_report_only_correction": "PRESERVED_BYTE_EXACT (b10eeb3a...); mechanism reproduces; "
                                             "CORRECTION_NOT_CONFIRMED published verbatim; CC6/CC7 gap disclosed",
            "item_2_conditional_re_measure": "NOT_YET_DISCRIMINATING re-confirmed by this run's own instrument "
                                             "execution (P1 true, P2 false, P3 false); not executed",
            "item_3_standing_falsification_record": "untouched; PRODUCT_FALSIFIED on packet-of-record 39319405429",
        },
        "network": "authenticated READ-ONLY GitHub REST GETs only (workflow credential, bytes never committed); "
                   "no retrieval, no legal-content, no model-provider calls; no GitHub state written",
        "posture_flags_unchanged": True,
        "accepted_run_id_unchanged": True,
    }

    d["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN} verified the persisted producer snapshot of run {SNAP} (head b95f0e93) "
        "and made it audit-ready: root cause of the failed promotion is now ESTABLISHED from the committed "
        "audit job-log body (free-usage quota on the selected free model, rc=1, not in the retry set), all 25 "
        "snapshot files preserved, both skipped workflow validations reproduced PASS, nested evidence_refs "
        "ALL_RESOLVE, reused multilingual/provenance tests executed under the documented no-pytest shim with "
        "their successor-invalid pin-drift failures preserved, v68 item (1) correction preserved byte-exact "
        "with the CC6/CC7 commit-attribution gap still disclosed, and item (2) re-confirmed "
        "NOT_YET_DISCRIMINATING (P2 false, P3 false) so no conditional re-measure was executed. "
        "No frozen bar, rubric, threshold or verdict contract edited; no bar moved; no serve verdict; both "
        "DO-NOT-SERVE orders stand; all posture flags false. Snapshot is AUDIT-READY, not AUDITED: status "
        "stays PENDING_INDEPENDENT_AUDIT. Next same-question work after an accepted audit: nothing further "
        "until Core Product lands the rejection/incumbent leg AND regenerates the full flagship family."
    )

    for r in NEW_REFS:
        if r not in d["evidence_refs"]:
            d["evidence_refs"].append(r)

    # Integrity assertions (fail loudly rather than publish a lossy state).
    assert set(original_keys) <= set(d), "a key was removed"
    assert list(original_refs) == d["evidence_refs"][:len(original_refs)], "existing refs were reordered/removed"
    assert d["accepted_run_id"] == 40258497460
    assert d["continue_recommended"] is False
    assert d["direction_version"] == 68
    assert d["cycle_status"] == "COMPLETE"
    for f in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
              "ready_for_owner_session", "owner_decision_required"):
        assert d[f] is False, f

    # indent=2 matches the snapshot's own formatting at b95f0e93 so the additive
    # pass produces a minimal diff instead of a whole-file reformat.
    payload = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    STATE.write_text(payload, encoding="utf-8")
    TWIN.write_text(payload, encoding="utf-8")

    after_sha = hashlib.sha256(STATE.read_bytes()).hexdigest()
    print(json.dumps({
        "keys_before": len(original_keys), "keys_after": len(d),
        "refs_before": len(original_refs), "refs_after": len(d["evidence_refs"]),
        "sha_before": original_sha, "sha_after": after_sha,
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "accepted_run_id": d["accepted_run_id"], "continue_recommended": d["continue_recommended"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
