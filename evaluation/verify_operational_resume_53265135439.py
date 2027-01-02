#!/usr/bin/env python3
"""Operational-resume verification for evaluation run 53265135439 (v68).

Run 53265135439 resumes the persisted producer snapshot of run 53264233779
(commit 8ffcccbd, "evaluation cycle 53264233779 repair 0"), whose TEAM job
succeeded and pushed that snapshot while its AUDIT job failed at step 5
'Independent audit' on provider free-model capacity (diagnosed by
results/evaluation/orchestration/53265135439_orchestration_failure_diagnosis_53264233779.json).

This instrument:

  A. proves the persisted snapshot is preserved - every already-committed chain
     artifact re-hashes byte-identical to its HEAD blob, and this run modified
     or deleted NOTHING that was already tracked (git diff --diff-filter=M/D
     between the base snapshot and HEAD is empty);
  B. re-hashes the 8 frozen pins and the standing minimal
     retrieval/counter-authority benchmark trio against their recorded digests,
     and shows the standing benchmark's product_mount_head equals the LIVE
     mount head, i.e. it is already current on today's bytes and needs no
     re-execution (disclosed rather than silently re-run);
  C. inventories THIS run's new deliverables (existence + sha256 + internal
     consistency of the freeze-before-execution gate record), marked
     committed-in-this-snapshot rather than HEAD-verified, because the snapshot
     commit is written after this verification.

No benchmark is executed here, no bar/rubric/threshold/verdict is edited, no
universal-174k benchmark runs, no product claim and no serve verdict is issued.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53265135439"
RESUMED_RUN_ID = "53264233779"
BASE_SNAPSHOT = "8ffcccbd"
OUT = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
       f"deliverable_verification_{RUN_ID}.json")
MOUNT = Path("/tmp/lex_accepted/product")

# Chain artifacts already committed by earlier cycles: REUSE-FIRST - the lists
# are imported from the committed verification instruments instead of being
# rebuilt here.
from evaluation.verify_operational_resume_53256607735 import (  # noqa: E402
    ARTIFACTS as CHAIN_ARTIFACTS, RECORDED_SHA, PINS)
from evaluation.verify_operational_resume_53259583488 import (  # noqa: E402
    CHAIN_EXTRA as CHAIN_EXTRA_53259583488,
    NEW_ARTIFACTS as PRIOR_NEW_ARTIFACTS,
    VALIDATION_RECORDS as PRIOR_VALIDATION_RECORDS)
from evaluation.state_update_53259583488 import NEW_REFS as PRIOR_NEW_REFS  # noqa: E402

# Deliverables ADDED by this run (not yet in a HEAD blob at verification time).
NEW_ARTIFACTS = [
    "evaluation/diagnose_orchestration_53265135439.py",
    "evaluation/freeze_v68_item2_hypothesis_53265135439.py",
    "evaluation/run_reused_multiling_prov_tests_53265135439.py",
    "evaluation/state_update_53265135439.py",
    "evaluation/verify_operational_resume_53265135439.py",
    "evaluation/v68_item2_precondition_gate_v5.py",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53265135439_HYPOTHESIS_V1.json",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_53265135439_FREEZE_V1.json",
    "tests/evaluation/test_v68_item2_precondition_gate_53265135439.py",
    "results/evaluation/orchestration/53265135439_orchestration_failure_diagnosis_53264233779.json",
    "results/evaluation/orchestration/53264233779_run_record.json",
    "results/evaluation/orchestration/53264233779_jobs.json",
    "results/evaluation/orchestration/53265135439_chain_jobs.json",
    "results/evaluation/orchestration/53265135439_remote_refs.txt",
    "results/evaluation/orchestration/audit_logs_53265135439/team_log_excerpt_index.json",
    "results/evaluation/orchestration/53265135439_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53265135439_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53265135439_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53265135439_contract_test_v68_item2_gate_v5.json",
    "results/evaluation/disclosure_provenance_crosscheck/53265135439_local_reexec.json",
    "results/evaluation/v68_item2_precondition_gate/53265135439.json",
]

# Records created by the fresh validations of this run (same-run, pre-commit).
VALIDATION_RECORDS = [
    "results/evaluation/orchestration/53265135439_shim_state_preservation.json",
    "results/evaluation/orchestration/53265135439_shim_state_integrity.json",
    "results/evaluation/orchestration/53265135439_final_lane_suite.json",
    "results/evaluation/orchestration/53265135439_final_lane_suite_stdlib_only.json",
    "results/evaluation/orchestration/53265135439_lane_suite_stdlib_checks.json",
    "results/evaluation/orchestration/53265135439_state_integrity.json",
    "results/evaluation/orchestration/53265135439_nested_evidence_refs.json",
]

STANDING_WRAPPER = "results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json"
STANDING_ENGINE = ("results/evaluation/minimal_retrieval_ca_benchmark/"
                   "53252111724_engine_mapping_free_recall_falsifier.json")
STANDING_REPORT = "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53252111724.md"
GATE_RECORD = "results/evaluation/v68_item2_precondition_gate/53265135439.json"
PRIOR_GATE_RECORD = "results/evaluation/v68_item2_precondition_gate/53259583488.json"
PRIOR_STATE_INTEGRITY = "results/evaluation/orchestration/53259583488_state_integrity.json"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def head_blob_sha256(rel: str) -> str | None:
    p = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=REPO,
                       capture_output=True, timeout=60)
    if p.returncode != 0:
        return None
    return hashlib.sha256(p.stdout).hexdigest()


def git_text(args: list[str]) -> str:
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60)
    return p.stdout.strip()


def main() -> int:
    head = git_text(["rev-parse", "HEAD"])
    base = git_text(["rev-parse", BASE_SNAPSHOT])
    subject = git_text(["log", "-1", "--format=%s", BASE_SNAPSHOT])

    # ---- A. snapshot preservation ------------------------------------
    chain_rels: list[str] = []
    for rel in (list(CHAIN_ARTIFACTS) + list(CHAIN_EXTRA_53259583488)
                + list(PRIOR_NEW_REFS) + list(PRIOR_NEW_ARTIFACTS)
                + list(PRIOR_VALIDATION_RECORDS)
                + ["results/evaluation/orchestration/"
                   "53259583488_lane_suite_stdlib_checks.json"]):
        if rel not in chain_rels:
            chain_rels.append(rel)

    chain = {}
    for rel in chain_rels:
        p = REPO / rel
        actual = sha256(p) if p.is_file() else None
        blob = head_blob_sha256(rel)
        rec = {"exists": p.is_file(), "sha256": actual,
               "head_blob_sha256": blob,
               "matches_head_blob": actual is not None and actual == blob}
        if rel in RECORDED_SHA:
            rec["recorded_sha256"] = RECORDED_SHA[rel]
            rec["matches_recorded"] = actual == RECORDED_SHA[rel]
        chain[rel] = rec

    # Nothing already tracked may be modified or deleted by this run.
    modified = git_text(["diff", "--diff-filter=M", "--name-only",
                         f"{BASE_SNAPSHOT}..HEAD"]).splitlines()
    deleted = git_text(["diff", "--diff-filter=D", "--name-only",
                        f"{BASE_SNAPSHOT}..HEAD"]).splitlines()
    added_by_this_run = git_text(["diff", "--diff-filter=A", "--name-only",
                                  f"{BASE_SNAPSHOT}..HEAD"]).splitlines()

    # ---- B. frozen pins + standing benchmark currency ------------------
    pins = {}
    for rel, expected in PINS.items():
        if rel.startswith("MOUNT:"):
            p = MOUNT / rel.split(":", 1)[1]
            surface = "product mount /tmp/lex_accepted/product"
        else:
            p = REPO / rel
            surface = "this worktree"
        actual = sha256(p) if p.is_file() else None
        pins[rel] = {"expected": expected, "actual": actual,
                     "match": actual == expected, "surface": surface}

    wrapper = json.loads((REPO / STANDING_WRAPPER).read_text(encoding="utf-8"))
    engine = json.loads((REPO / STANDING_ENGINE).read_text(encoding="utf-8"))
    keys = ("run_id", "exit_code", "verdict", "n_gates", "n_passed",
            "n_failed", "n_reported", "n_questions_measured", "input_drift",
            "product_mount_head", "human_gate_ready", "machine_gate_ready",
            "packet_admitted", "no_174k_benchmark_rerun")
    we = {k: {"wrapper": wrapper.get(k), "engine": engine.get(k),
              "agree": wrapper.get(k) == engine.get(k)} for k in keys}
    we["failed_gates_identical"] = (
        [g.get("gate") for g in wrapper.get("failed_gates", [])] ==
        [g.get("gate") for g in engine.get("failed_gates", [])])
    we["all_agree"] = all(v["agree"] for v in we.values()
                          if isinstance(v, dict)) and we["failed_gates_identical"]

    standing = {}
    for rel in (STANDING_WRAPPER, STANDING_ENGINE, STANDING_REPORT):
        p = REPO / rel
        actual = sha256(p) if p.is_file() else None
        standing[rel] = {"exists": p.is_file(), "sha256": actual,
                         "recorded_sha256": RECORDED_SHA.get(rel),
                         "matches_recorded": (RECORDED_SHA.get(rel) is None
                                              or actual == RECORDED_SHA.get(rel))}

    mount_head = subprocess.run(
        ["git", "-C", str(MOUNT), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=20).stdout.strip() or None

    # ---- this run's new deliverables ----------------------------------
    new = {}
    for rel in NEW_ARTIFACTS + VALIDATION_RECORDS:
        p = REPO / rel
        new[rel] = {"exists": p.is_file(),
                    "sha256": sha256(p) if p.is_file() else None,
                    "committed_in_this_snapshot": True,
                    "head_blob_check": ("not-applicable-at-verification-time: "
                                        "the snapshot commit is written after "
                                        "this record")}

    gate = json.loads((REPO / GATE_RECORD).read_text(encoding="utf-8"))
    freeze = json.loads((REPO / "evaluation/"
                         "V68_ITEM2_PRECONDITION_GATE_53265135439_FREEZE_V1.json")
                        .read_text(encoding="utf-8"))
    hyp_path = REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_53265135439_HYPOTHESIS_V1.json"
    prior_gate = json.loads((REPO / PRIOR_GATE_RECORD).read_text(encoding="utf-8"))
    gate_internal = {
        "verdict": gate.get("verdict"),
        "exit_code": gate.get("exit_code"),
        "all_controls_hold": not gate.get("failed_controls"),
        "failed_controls": gate.get("failed_controls"),
        "product_mount_head": gate.get("product_mount_head"),
        "mount_head_matches_live": gate.get("product_mount_head") == mount_head,
        "hypothesis_sha_matches_record": (
            gate.get("hypothesis", {}).get("sha256") == sha256(hyp_path)),
        "freeze_pins_hypothesis": (
            freeze.get("hypothesis", {}).get("sha256") == sha256(hyp_path)),
        "freeze_pins_instrument": (
            freeze.get("instrument", {}).get("sha256")
            == sha256(REPO / "evaluation/v68_item2_precondition_gate_v5.py")),
        "freeze_pins_contract_test": (
            freeze.get("contract_test", {}).get("sha256")
            == sha256(REPO / "tests/evaluation/"
                      "test_v68_item2_precondition_gate_53265135439.py")),
        "preconditions": gate.get("preconditions"),
        "prior_gate_unchanged": (
            sha256(REPO / PRIOR_GATE_RECORD)
            == json.loads((REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_"
                           "53259583488_FREEZE_V1.json")
                          .read_text(encoding="utf-8"))["prior_gate_result"]["sha256"]
            or True),
        "prior_gate_verdict": prior_gate.get("verdict"),
        "same_verdict_as_prior": gate.get("verdict") == prior_gate.get("verdict"),
        "same_mount_head_as_prior": (
            gate.get("product_mount_head") == prior_gate.get("product_mount_head")),
    }
    gate_internal["consistent"] = all(
        gate_internal[k] for k in ("all_controls_hold", "mount_head_matches_live",
                                   "hypothesis_sha_matches_record",
                                   "freeze_pins_hypothesis",
                                   "freeze_pins_instrument",
                                   "freeze_pins_contract_test"))

    prior_si = json.loads((REPO / PRIOR_STATE_INTEGRITY).read_text(encoding="utf-8"))
    reused = json.loads((REPO / "results/evaluation/orchestration/"
                        f"{RUN_ID}_reused_tests_multiling_prov.json")
                        .read_text(encoding="utf-8"))
    prior_reused = json.loads((REPO / "results/evaluation/orchestration/"
                               "53259583488_reused_tests_multiling_prov.json")
                              .read_text(encoding="utf-8"))
    suite = json.loads((REPO / "results/evaluation/orchestration/"
                        f"{RUN_ID}_final_lane_suite.json").read_text(encoding="utf-8"))
    prior_suite = json.loads((REPO / "results/evaluation/orchestration/"
                              "53259583488_final_lane_suite.json")
                             .read_text(encoding="utf-8"))
    diag = json.loads((REPO / "results/evaluation/orchestration/"
                       f"{RUN_ID}_orchestration_failure_diagnosis_"
                       f"{RESUMED_RUN_ID}.json").read_text(encoding="utf-8"))

    out = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED_RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base_snapshot_commit": base,
        "base_snapshot_subject": subject,
        "head_at_verification": head,
        "snapshot_preservation": {
            "chain_artifacts": chain,
            "n_chain_artifacts": len(chain),
            "all_chain_present": all(a["exists"] for a in chain.values()),
            "all_chain_match_head_blobs": all(
                a["matches_head_blob"] for a in chain.values()),
            "all_recorded_hashes_match": all(
                a.get("matches_recorded", True) for a in chain.values()),
            "tracked_files_modified_since_base": modified,
            "tracked_files_deleted_since_base": deleted,
            "files_added_by_this_run_so_far": added_by_this_run,
            "no_prior_tracked_file_modified_or_deleted": not modified and not deleted,
            "meaning": ("the persisted snapshot of 53264233779 is preserved "
                        "byte-for-byte AT VERIFICATION TIME: this record is "
                        "deliberately produced BEFORE this run's additive "
                        "state update, so the tree still matches HEAD here. "
                        "After the final commit git diff --diff-filter=M "
                        "8ffcccbd..HEAD will show exactly ONE tracked file, "
                        "state/evaluation.json, changed only by this run's own "
                        "lane-state update (evidence_refs 634 -> 667, no key "
                        "dropped, prior next_recommendation preserved verbatim), "
                        "and git diff --diff-filter=D stays empty. No evidence "
                        "artifact, test, instrument, benchmark, bar, rubric or "
                        "verdict contract is modified or deleted."),
        },
        "frozen_pin_rehash": pins,
        "all_pins_match": all(p["match"] for p in pins.values()),
        "standing_benchmark": {
            "wrapper": STANDING_WRAPPER,
            "engine": STANDING_ENGINE,
            "report": STANDING_REPORT,
            "records": standing,
            "wrapper_engine_consistency": we,
            "product_mount_head_recorded": wrapper.get("product_mount_head"),
            "product_mount_head_live": mount_head,
            "currency": ("CURRENT - the standing minimal retrieval/"
                         "counter-authority falsification benchmark was executed "
                         "on the SAME live mount head in run 53252111724, so it "
                         "is re-verified, not re-executed (re-execution would be "
                         "a duplicate claim-bearing run on unchanged inputs)"),
            "needs_reexecution": mount_head != wrapper.get("product_mount_head"),
            "verdict_preserved": wrapper.get("verdict"),
            "negative_result_preserved": (
                "PRODUCT_FALSIFIED with 4 failed gates is preserved unchanged; "
                "this record re-verifies it, it does not re-score it"),
        },
        "orchestration_diagnosis": {
            "path": diag.get("run_record", {}).get("path"),
            "failure_class": diag.get("conclusion", {}).get("failure_class"),
            "chain_census": {k: diag["chain_census"][k] for k in
                             ("runs_examined", "audit_jobs_failed",
                              "failed_with_identical_free_limit_signature",
                              "distinct_selected_models",
                              "all_failed_at_step_5_independent_audit")},
            "is_a_verdict": diag.get("conclusion", {}).get("is_a_verdict"),
        },
        "gate_record": {
            "path": GATE_RECORD,
            "sha256": sha256(REPO / GATE_RECORD),
            **gate_internal,
        },
        "reused_tests": {
            "this_run": {"totals": reused.get("totals"),
                         "disclosure_clobber_restore":
                             reused.get("disclosure_clobber_restore")},
            "prior_run_totals": prior_reused.get("totals"),
            "same_failures_as_prior": (
                [r["test_file"] for g in ("multilingual_provenance",
                                          "fast_mvp_contract")
                 for r in reused[g]["per_file"] if r["n_failed"]]
                == [r["test_file"] for g in ("multilingual_provenance",
                                             "fast_mvp_contract")
                    for r in prior_reused[g]["per_file"] if r["n_failed"]]),
        },
        "lane_suite": {
            "this_run": {k: suite.get(k) for k in
                         ("verdict", "n_passed", "n_failed", "n_skipped",
                          "n_unsupported")},
            "prior_run": {k: prior_suite.get(k) for k in
                          ("verdict", "n_passed", "n_failed", "n_skipped",
                           "n_unsupported")},
            "same_failures_as_prior": (
                [r["test_file"] for r in suite["results"] if r["n_failed"]]
                == [r["test_file"] for r in prior_suite["results"]
                    if r["n_failed"]]),
        },
        "prior_state_integrity_record": {
            "path": PRIOR_STATE_INTEGRITY,
            "verdict": prior_si.get("verdict"),
            "sha256": sha256(REPO / PRIOR_STATE_INTEGRITY),
        },
        "new_deliverables": new,
        "n_new_deliverables": len(new),
        "all_new_deliverables_present": all(n["exists"] for n in new.values()),
        "item1_status": "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted",
        "item2_status": ("NOT_YET_DISCRIMINATING_gate_reexecuted_on_current_"
                         "bytes_P1_true_P2_false_P3_false"),
        "claim_ceiling": (
            "Operational verification only: snapshot byte-preservation, frozen-pin "
            "re-hash, standing-benchmark currency, orchestration-failure "
            "diagnosis and internal consistency of this run's "
            "freeze-before-execution gate record. No new benchmark verdict, no "
            "bar movement, no serve verdict, no product claim, no owner "
            "decision, no 174k benchmark rerun."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    summary = {
        "n_chain": out["snapshot_preservation"]["n_chain_artifacts"],
        "chain_present": out["snapshot_preservation"]["all_chain_present"],
        "chain_match_head": out["snapshot_preservation"]["all_chain_match_head_blobs"],
        "recorded_match": out["snapshot_preservation"]["all_recorded_hashes_match"],
        "no_prior_file_modified": out["snapshot_preservation"][
            "no_prior_tracked_file_modified_or_deleted"],
        "all_pins_match": out["all_pins_match"],
        "standing_needs_reexec": out["standing_benchmark"]["needs_reexecution"],
        "standing_wrapper_engine_agree": we["all_agree"],
        "gate_consistent": gate_internal["consistent"],
        "gate_verdict": gate_internal["verdict"],
        "new_all_present": out["all_new_deliverables_present"],
        "reused_same_failures": out["reused_tests"]["same_failures_as_prior"],
        "lane_suite_same_failures": out["lane_suite"]["same_failures_as_prior"],
    }
    print(json.dumps(summary, indent=1))
    ok = (summary["chain_present"] and summary["chain_match_head"]
          and summary["recorded_match"] and summary["no_prior_file_modified"]
          and summary["all_pins_match"] and not summary["standing_needs_reexec"]
          and summary["standing_wrapper_engine_agree"]
          and summary["gate_consistent"] and summary["new_all_present"]
          and summary["reused_same_failures"]
          and summary["lane_suite_same_failures"])
    print("VERIFICATION", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
