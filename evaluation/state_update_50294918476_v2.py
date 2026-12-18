#!/usr/bin/env python3
"""Second additive state pass for run 50294918476: register committed public
REST evidence and refine the run stamp's diagnosis from INFERENCE to the
REST-ESTABLISHED exact failure. No key or evidence_ref is removed; twins are
written from one identical byte string.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
RUN = "50294918476"

NEW_REFS = [
    "evaluation/state_update_50294918476_v2.py",
    "results/evaluation/orchestration/50293279626_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50293279626_github_api/jobs_50293279626.json",
    "results/evaluation/orchestration/50293279626_github_api/run_50293279626.json",
    "results/evaluation/orchestration/50293279626_github_api/checkruns_suite_135918628248.json",
    "results/evaluation/orchestration/50293279626_github_api/annotations_audit_155133449499.json",
    "results/evaluation/operational_resume_50294918476/diagnosis_50294918476_BEFORE_GITHUB_REST.json",
]


def main() -> int:
    original_bytes = STATE.read_bytes()
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    d = json.loads(original_bytes)
    original_keys = set(d.keys())
    original_refs = list(d.get("evidence_refs", []))

    d[f"state_sha256_before_{RUN}_v2"] = original_sha

    stamp = d[f"operational_resume_{RUN}"]
    stamp["diagnosis"] = (
        "EXACT FAILURE ESTABLISHED from committed public REST captures "
        "(results/evaluation/orchestration/50293279626_github_api/MANIFEST.json): "
        "team job 155128575393 success (producer validations steps 7/9 passed, not skipped); "
        "audit job 155133449499 FAILED at step 5 'Independent audit' (12:25:28Z-12:25:44Z) "
        "with exit code 1 (annotation 'Process completed with exit code 1.', no error string), "
        "steps 6/7 skipped; no CYCLE_50293279626_GATE.json; no accept commit; state last written "
        "at 364e041d. Re-dispatch explained by reproduced jq // dead-code guard (requirement 13). "
        "ROOT CAUSE of rc1 (quota/auth/quantum) remains INFERENCE (no public log body). "
        "Operational/control-plane defect, not a verdict (requirement 20). "
        "Supersedes _BEFORE_GITHUB_REST.json diagnosis, preserved."
    )
    stamp["audit_status"] = "PENDING_INDEPENDENT_AUDIT (audit-ready = auditable, not audited)"
    stamp["network_calls"] = "4 unauthenticated public GitHub REST reads captured verbatim; no GitHub state written"

    new_refs = [r for r in NEW_REFS if r not in d["evidence_refs"]]
    d["evidence_refs"] = d["evidence_refs"] + new_refs
    d[f"evidence_refs_added_count_{RUN}_v2"] = len(new_refs)

    assert original_keys.issubset(set(d.keys()))
    assert set(original_refs).issubset(set(d["evidence_refs"]))
    assert d["accepted_run_id"] == 40258497460
    assert d["continue_recommended"] is False
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert d[flag] is False, flag

    payload = (json.dumps(d, indent=2) + "\n").encode("utf-8")
    STATE.write_bytes(payload)
    TWIN.write_bytes(payload)
    print(json.dumps({
        "run_id": RUN,
        "pass": "v2_rest_evidence",
        "state_sha256_before": original_sha,
        "state_sha256_after": hashlib.sha256(payload).hexdigest(),
        "keys_before": len(original_keys),
        "keys_after": len(d.keys()),
        "refs_before": len(original_refs),
        "refs_after": len(d["evidence_refs"]),
        "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
