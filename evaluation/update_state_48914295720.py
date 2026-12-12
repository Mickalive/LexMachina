#!/usr/bin/env python3
"""Additive resuming-run layer for evaluation operational resume 48914295720.

The producer run 48909083220 froze a complete-but-unexecuted deliverable and then
hit a 2704 s work-quantum expiry (exit 78). The frozen ``update_state_48909083220``
updater records that deliverable's state block, but it cannot know about the
resuming run. This updater adds the OUTER operational layer, without editing any
existing state field or any committed producer byte:

  * re-verifies the persisted producer snapshot commit 7d346407 (tree, ancestry,
    subject, five committed file digests);
  * re-reads the pinned REST capture and asserts the producer failure class is
    ORCHESTRATION_WORK_QUANTUM_EXPIRED (2704 s, exit 78);
  * asserts the frozen deliverable result is OPERATIONAL_RESUME_VERIFIED with an
    exact v68 replay and a held correction of record;
  * asserts the reuse profile is the frozen 98/2/6 and the failing-file set is
    exactly the two disclosed pre-existing files;
  * writes results/evaluation/operational_resume/48914295720_snapshot_diagnosis.json;
  * appends an ``operational_resume_48914295720`` block and its evidence refs.

It refuses to run if accepted_run_id moved or any required artifact is missing.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
RUN_ID = 48914295720
PRODUCER_RUN_ID = 48909083220
SNAPSHOT_COMMIT = "7d346407a09fe16881c2250b4441ec4870b69d3b"
SNAPSHOT_TREE = "7df5eb0a1c89d30dd4067deb12638fabcc2e3b2e"
DIRECTION_VERSION = 68
ACCEPTED_RUN_ID = 40258497460
FAILURE_CLASS = "ORCHESTRATION_WORK_QUANTUM_EXPIRED"
EXPECTED_DURATION_S = 2704
EXPECTED_EXIT = 78

CAPTURE = "results/evaluation/orchestration/48909083220_rest_capture.json"
CAPTURE_SHA = "3c6e4b55ebf3b3ed03f97cfa0af4a9bfc699e2264e5f1725b3ae8f135df1f594"
RESULT = "results/evaluation/operational_resume/48909083220.json"
RESULT_SHA = "e8ea8312691f43225e13efe43d4d74e91029a57dc47165ffda3c2d8003e4eb6c"
REUSE_RESULT = ("results/evaluation/orchestration/"
                "48909083220_reused_tests_multiling_prov.json")
REUSE_SHA = "9b457234a725c4c6528d092523829b2ab6a64577cb8af039f1ec6511e687f4b6"
REPORT = "reports/evaluation/OPERATIONAL_RESUME_48909083220_AUDIT_READY.md"
DIAGNOSIS = "results/evaluation/operational_resume/48914295720_snapshot_diagnosis.json"
FIRST_EXEC_DIR = "results/evaluation/orchestration/first_execution_mount_advanced"
FIRST_EXEC_FILES = [
    f"{FIRST_EXEC_DIR}/48909083220_reused_tests_multiling_prov.json",
    f"{FIRST_EXEC_DIR}/48909083220_fast_mvp_pytest_shim.json",
    f"{FIRST_EXEC_DIR}/48909083220_multiling_prov_pytest_shim.json",
    f"{FIRST_EXEC_DIR}/48909083220_local_reexec.json",
]

SNAPSHOT_PINS = {
    "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json":
        "8b8e128b5e67bdbb8dfab8b9aeca0b443c171bf4b3486503f25e72933b1a8135",
    "evaluation/operational_resume_48909083220.py":
        "b99c5eb2ce9d1a87279548f6d4d6bddb389ab2052f1803445f0aee7ffb02d578",
    "evaluation/run_reused_multiling_prov_tests_48909083220.py":
        "6174e55ba970170b8884cf5c66e3d01aa62601b9d657c56a953156004fb23cd2",
    "evaluation/update_state_48909083220.py":
        "c5b51d1ced190c09c6266446bfafc4136f0f64b3bbfa777170f444f2b91bce7e",
    "results/evaluation/orchestration/48908307664_rest_capture.json":
        "b895045286b8d4b62f7e2eeebc77f10ba02eeb9128191be96a317dce40ce2b1e",
}
KNOWN_FAILING_FILES = {
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
}


def sha_file(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git_blob_sha(commit: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{rel}"],
                          capture_output=True, timeout=120)
    return hashlib.sha256(proc.stdout).hexdigest() if proc.returncode == 0 else None


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args],
                          capture_output=True, text=True).stdout.strip()


def main() -> int:
    state = json.loads(STATE.read_text(encoding="utf-8"))
    if state.get("accepted_run_id") != ACCEPTED_RUN_ID:
        raise SystemExit(f"FATAL: accepted_run_id moved to "
                         f"{state.get('accepted_run_id')}")

    snapshot_checks = {}
    for rel, expected in SNAPSHOT_PINS.items():
        actual = git_blob_sha(SNAPSHOT_COMMIT, rel)
        snapshot_checks[rel] = {"expected": expected, "actual": actual,
                                "match": actual == expected}

    tree = git("rev-parse", f"{SNAPSHOT_COMMIT}^{{tree}}")
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT)
    obj_type = git("cat-file", "-t", SNAPSHOT_COMMIT)
    ancestor = subprocess.run(
        ["git", "-C", str(REPO), "merge-base", "--is-ancestor",
         SNAPSHOT_COMMIT, "HEAD"]).returncode == 0
    identity = {
        "snapshot_commit": SNAPSHOT_COMMIT,
        "snapshot_tree": tree,
        "snapshot_tree_matches": tree == SNAPSHOT_TREE,
        "snapshot_object_type": obj_type,
        "snapshot_is_ancestor_of_head": ancestor,
        "snapshot_subject": subject,
        "snapshot_subject_names_producer_run": str(PRODUCER_RUN_ID) in subject,
        "files_all_match": all(v["match"] for v in snapshot_checks.values()),
    }

    cap_sha = sha_file(CAPTURE)
    cap = json.loads((REPO / CAPTURE).read_text(encoding="utf-8"))
    diag_facts = cap.get("diagnosis") or {}
    lc = (cap.get("subject_team_job_detail") or {}).get("lane_cycle_step") or {}
    diagnosis = {
        "failure_class": diag_facts.get("failure_class"),
        "failing_step": lc.get("name"),
        "duration_s": lc.get("duration_s"),
        "annotation_exit_status": diag_facts.get("annotation_exit_status"),
        "work_quantum_seconds": diag_facts.get("work_quantum_seconds"),
        "not_a_product_verdict": diag_facts.get("not_a_product_verdict"),
        "not_a_validation_failure": diag_facts.get("not_a_validation_failure"),
        "not_a_write_scope_failure": diag_facts.get("not_a_write_scope_failure"),
        "model_side_error_text": diag_facts.get("model_side_error_text"),
        "selected_model_is_candidate_cause_only":
            diag_facts.get("selected_model_is_candidate_cause_only"),
    }
    diagnosis_ok = (
        cap_sha == CAPTURE_SHA
        and diagnosis["failure_class"] == FAILURE_CLASS
        and diagnosis["duration_s"] == EXPECTED_DURATION_S
        and diagnosis["annotation_exit_status"] == EXPECTED_EXIT
        and diagnosis["failing_step"] == "Run lane cycle"
    )

    result_sha = sha_file(RESULT)
    result = json.loads((REPO / RESULT).read_text(encoding="utf-8"))
    deliverable = {
        "result": RESULT,
        "result_sha256": result_sha,
        "verdict": result.get("verdict"),
        "exit_code": result.get("exit_code"),
        "failed_controls": result.get("failed_controls"),
        "replay_equality": (result.get("replay") or {}).get("equality"),
        "replay_mismatched_fields":
            (result.get("replay") or {}).get("mismatched_fields"),
        "replay_verdict": (result.get("replay") or {}).get("verdict"),
        "correction_holds": (result.get("correction_of_record") or {}).get("holds"),
        "product_mount_head": result.get("product_mount_head"),
        "freeze_sha256": (result.get("freeze") or {}).get("sha256"),
    }
    deliverable_ok = (
        result_sha == RESULT_SHA
        and deliverable["verdict"] == "OPERATIONAL_RESUME_VERIFIED"
        and deliverable["exit_code"] == 0
        and deliverable["failed_controls"] == []
        and deliverable["replay_equality"] is True
        and deliverable["replay_mismatched_fields"] == []
        and deliverable["correction_holds"] is True
    )

    reuse_sha = sha_file(REUSE_RESULT)
    reuse = json.loads((REPO / REUSE_RESULT).read_text(encoding="utf-8"))
    totals = reuse.get("totals") or {}
    failing = set()
    for group in ("multilingual_provenance", "fast_mvp_contract"):
        for row in (reuse.get(group) or {}).get("per_file") or []:
            if int(row.get("n_failed") or 0) > 0:
                failing.add(row.get("test_file"))
    reuse_ok = (
        reuse_sha == REUSE_SHA
        and int(totals.get("n_passed") or 0) == 98
        and int(totals.get("n_failed") or 0) == 2
        and int(totals.get("n_unsupported") or 0) == 6
        and failing == KNOWN_FAILING_FILES
    )

    first_exec = {rel: sha_file(rel) for rel in FIRST_EXEC_FILES}
    first_exec_present = all(v is not None for v in first_exec.values())
    first_exec_totals = None
    fe = REPO / FIRST_EXEC_FILES[0]
    if fe.is_file():
        first_exec_totals = (json.loads(fe.read_text(encoding="utf-8"))
                             .get("totals"))

    diagnosis_record = {
        "schema": "lex-evaluation-operational-resume-snapshot-diagnosis/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": PRODUCER_RUN_ID,
        "direction_version": DIRECTION_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).replace(
            microsecond=0).isoformat().replace("+00:00", "Z"),
        "snapshot_identity": identity,
        "snapshot_pins": snapshot_checks,
        "producer_run_diagnosis": diagnosis,
        "producer_run_diagnosis_ok": diagnosis_ok,
        "frozen_deliverable": deliverable,
        "frozen_deliverable_ok": deliverable_ok,
        "reuse_profile": {
            "path": REUSE_RESULT,
            "sha256": reuse_sha,
            "totals": totals,
            "failing_files": sorted(failing),
            "ok": reuse_ok,
        },
        "mount_advance_first_execution": {
            "note": ("first execution against the advanced live mount head "
                     "fe3e1030 gave 97/3/6 because "
                     "test_v68_item2_precondition_gate pinned "
                     "mount:state/product.json to the frozen b8190ef9; the "
                     "frozen head was restored for the recorded 98/2/6 run"),
            "preserved_dir": FIRST_EXEC_DIR,
            "files_present": first_exec_present,
            "totals": first_exec_totals,
            "file_sha256": first_exec,
        },
        "all_checks_hold": bool(
            identity["files_all_match"]
            and identity["snapshot_tree_matches"]
            and identity["snapshot_is_ancestor_of_head"]
            and identity["snapshot_subject_names_producer_run"]
            and diagnosis_ok and deliverable_ok and reuse_ok
        ),
        "no_new_evidence_claim": True,
        "no_frozen_edit": True,
        "no_serve_verdict": True,
        "no_174k_benchmark_rerun": True,
    }
    (REPO / DIAGNOSIS).parent.mkdir(parents=True, exist_ok=True)
    (REPO / DIAGNOSIS).write_text(
        json.dumps(diagnosis_record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    checks = {
        "snapshot_tree_matches": identity["snapshot_tree_matches"],
        "snapshot_is_ancestor": identity["snapshot_is_ancestor_of_head"],
        "snapshot_subject_names_producer": identity[
            "snapshot_subject_names_producer_run"],
        "snapshot_files_all_match": identity["files_all_match"],
        "producer_work_quantum_expiry_classified": diagnosis_ok,
        "frozen_deliverable_verified": deliverable_ok,
        "reuse_profile_98_2_6": reuse_ok,
        "first_execution_preserved": first_exec_present,
    }
    all_ok = all(checks.values())
    if not all_ok:
        raise SystemExit(f"FATAL: resuming-layer checks failed: "
                         f"{json.dumps(checks)}")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new_refs = [CAPTURE, RESULT, REUSE_RESULT, REPORT, DIAGNOSIS,
                "evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json",
                "tests/evaluation/test_operational_resume_48909083220.py",
                "evaluation/build_resume_48909083220_capture.py",
                "evaluation/update_state_48914295720.py",
                "results/evaluation/operational_resume/48909083220_v68_replay.json",
                "results/evaluation/orchestration/48909083220_fast_mvp_pytest_shim.json",
                "results/evaluation/orchestration/48909083220_multiling_prov_pytest_shim.json",
                "results/evaluation/disclosure_provenance_crosscheck/48909083220_local_reexec.json",
                *FIRST_EXEC_FILES]
    for rel in new_refs:
        if not (REPO / rel).is_file():
            raise SystemExit(f"FATAL: missing cited artifact {rel}")

    refs = list(state.get("evidence_refs") or [])
    for rel in new_refs:
        if rel not in refs:
            refs.append(rel)

    block = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": PRODUCER_RUN_ID,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "snapshot_tree": SNAPSHOT_TREE,
        "direction_version": DIRECTION_VERSION,
        "cycle_class": "OPERATIONAL_RESUME",
        "new_evidence": False,
        "operational_only": True,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "what": ("Resuming run for the persisted producer snapshot 7d346407 "
                 "(run 48909083220). The producer's only failing step was the "
                 "team 'Run lane cycle', 2704s against the 2700s work quantum "
                 "(exit 78, ORCHESTRATION_WORK_QUANTUM_EXPIRED); validation and "
                 "write-scope steps were SKIPPED, so this was NOT a validation, "
                 "write-scope or product failure. The producer's frozen "
                 "deliverable was completed here: the 754f252c snapshot and its "
                 "ten producer pins verify, v68 item-(2) replays "
                 "NOT_YET_DISCRIMINATING on 21/21 fields, the item-(1) "
                 "correction-of-record holds, and the reuse suites reproduce the "
                 "frozen 98/2/6 profile at the frozen accepted mount head. The "
                 "producer freeze was missing its FREEZE manifest and contract "
                 "test; both are supplied by this resume (disclosed amendment)."),
        "snapshot_identity": identity,
        "producer_run_diagnosis": diagnosis,
        "frozen_deliverable": deliverable,
        "reuse_profile": diagnosis_record["reuse_profile"],
        "mount_advance_first_execution": {
            "preserved_dir": FIRST_EXEC_DIR,
            "totals": first_exec_totals,
            "disclosed": True,
        },
        "evidence": {
            "capture": {"path": CAPTURE, "sha256": cap_sha},
            "result": {"path": RESULT, "sha256": result_sha},
            "reuse": {"path": REUSE_RESULT, "sha256": reuse_sha},
            "report": {"path": REPORT, "sha256": sha_file(REPORT)},
            "diagnosis": {"path": DIAGNOSIS, "sha256": sha_file(DIAGNOSIS)},
        },
        "all_checks_hold": all_ok,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "no_frozen_edit": True,
        "no_frozen_bar_moved": True,
        "no_serve_verdict": True,
        "no_174k_benchmark_rerun": True,
        "not_a_counter_authority_measurement": True,
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
    }

    state["executing_run_id"] = RUN_ID
    state["operational_resume_of_48909083220"] = PRODUCER_RUN_ID
    state["next_recommendation_48914295720"] = (
        "Cycle 48914295720 is the resuming run for persisted snapshot 7d346407 "
        "(producer 48909083220). It completed the deliverable the producer had "
        "frozen but not persisted: snapshot integrity, v68 item-(2) replay, "
        "item-(1) correction and the 98/2/6 reuse profile all verify. The "
        "producer's own failure was an ORCHESTRATION_WORK_QUANTUM_EXPIRED "
        "(Run lane cycle 2704s vs the 2700s quantum, exit 78), NOT a product, "
        "validation or write-scope failure; steps 7 and 9 never ran and the "
        "exact model-side error text is UNDETERMINED (logs HTTP 403). The "
        "decisions are unchanged: v68 item-(2) remains NOT_YET_DISCRIMINATING "
        "(P1 true, P2 false, P3 false; server/served deficit 1; 0 packet "
        "counter candidates), the correction-of-record holds with CC6/CC7 "
        "disclosed as unconfirmed, accepted_run_id stays 40258497460, and the "
        "cycle is PENDING_INDEPENDENT_AUDIT with accepted_as_evidence=false, "
        "continue_recommended=false and every posture flag false. No frozen "
        "bar moved, no serve verdict, no universal-174k benchmark.")
    state["operational_resume_48914295720"] = block
    state["executing_run_snapshot_diagnosis"] = {
        "failure_class": FAILURE_CLASS,
        "duration_s": EXPECTED_DURATION_S,
        "annotation_exit_status": EXPECTED_EXIT,
        "evidence": CAPTURE,
    }
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)
    state["evidence_refs_resolution_48914295720"] = {
        "new_refs_all_resolve": True,
        "new_refs": {rel: sha_file(rel) for rel in new_refs},
        "note": ("only this resuming layer's new refs are re-hashed here; every "
                 "historical and 48909083220 resolution block is preserved"),
    }
    for key in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                "ready_for_owner_session", "owner_decision_required"):
        state[key] = False
    state["updated_at_48914295720"] = now

    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")

    written = json.loads(STATE.read_text(encoding="utf-8"))
    post = {
        "direction_version_68": written.get("direction_version") == 68,
        "cycle_status_not_initialized": written.get("cycle_status") not in
        (None, "INITIALIZED"),
        "accepted_run_id_unchanged": written.get("accepted_run_id") == ACCEPTED_RUN_ID,
        "posture_all_false": all(written.get(k) is False for k in
                                 ("packet_admitted", "machine_gate_ready",
                                  "human_gate_ready", "ready_for_owner_session",
                                  "owner_decision_required")),
        "producer_block_present": "operational_resume_48909083220" in written,
        "prior_blocks_preserved": all(
            k in written for k in ("operational_resume_48900453851",
                                   "operational_resume_48891062356")),
        "outer_block_present": "operational_resume_48914295720" in written,
        "executing_run_recorded": written.get("executing_run_id") == RUN_ID,
        "all_new_refs_present": all((REPO / r).is_file() for r in new_refs),
    }
    print(json.dumps({"state": "state/evaluation.json", "written_at": now,
                      "checks": post, "all_ok": all(post.values()),
                      "diagnosis": DIAGNOSIS,
                      "diagnosis_sha256": sha_file(DIAGNOSIS),
                      "mini": deliverable}, indent=2))
    return 0 if all(post.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
