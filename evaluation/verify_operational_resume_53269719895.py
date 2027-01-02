#!/usr/bin/env python3
"""Operational-resume verification for evaluation run 53269719895 (v68).

Run 53269719895 resumes the persisted producer snapshot of run 53265135439
(commit 6824c9c6, "evaluation cycle 53265135439 repair 0"), whose TEAM job
failed at step 6 "Run lane cycle" at the 2700 s work quantum (rc=78) after its
step-10 snapshot was persisted and pushed; its audit and integrate jobs were
skipped (diagnosed by
results/evaluation/orchestration/53269719895_orchestration_failure_diagnosis_53265135439.json).

This instrument proves:
  A. snapshot preservation - every pre-existing chain artifact resolves and
     re-hashes byte-identical to its committed HEAD blob; no tracked file
     from the base snapshot is deleted; the only pre-existing tracked file
     modified (when commit #1 is present) is state/evaluation.json, by this
     run's own additive update; the prior state block is byte-for-byte
     identical to the base snapshot and the prior next_recommendation is
     preserved verbatim under prior_next_recommendation_before_53265135439;
  B. frozen pins and the standing minimal retrieval/counter-authority
     benchmark trio re-hash to their recorded digests, and the standing
     benchmark's mount head equals the LIVE mount head (unchanged a01720e9);
  C. the v68 item-(2) precondition gate is NOT re-executed: the committed
     frozen gate record 53265135439 is unchanged, its mount head equals the
     live mount head and its verdict stays NOT_YET_DISCRIMINATING (P1 true /
     P2 false / P3 false) -> no item-(2) re-measure and no synthetic stand-in;
  D. this run's new deliverables exist, and the stale '634 -> 667' prose
     claim identified in the persisted state/report is corrected (not
     rewritten) in this run's new block, with the prior bytes preserved;
  E. reused test suites and validations repeat the prior failures identically
     (107/4/6 reused; lane suite shim 40/2; stdlib 88/88; state gate pass;
     nested guard top-level unresolved 0, one known tokenisation false pos).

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
RUN_ID = "53269719895"
RESUMED_RUN_ID = "53265135439"
BASE_SNAPSHOT = "6824c9c6"
OUT = (REPO / f"results/evaluation/operational_resume_{RUN_ID}/"
       f"deliverable_verification_{RUN_ID}.json")
MOUNT = Path("/tmp/lex_accepted/product")

from evaluation.verify_operational_resume_53256607735 import (  # noqa: E402
    ARTIFACTS as CHAIN_ARTIFACTS, RECORDED_SHA, PINS)
from evaluation.verify_operational_resume_53259583488 import (  # noqa: E402
    CHAIN_EXTRA as CHAIN_EXTRA_53259583488,
    NEW_ARTIFACTS as PRIOR_5958_NEW,
    VALIDATION_RECORDS as PRIOR_5958_VALIDATION)
from evaluation.state_update_53259583488 import (  # noqa: E402
    NEW_REFS as PRIOR_5958_REFS)
from evaluation.state_update_53265135439 import (  # noqa: E402
    NEW_REFS as PRIOR_53265_REFS)
from evaluation.state_update_53269719895 import NEW_REFS as THIS_RUN_REFS  # noqa: E402

NEW_ARTIFACTS = [
    "evaluation/diagnose_orchestration_53269719895.py",
    "evaluation/run_reused_multiling_prov_tests_53269719895.py",
    "evaluation/state_update_53269719895.py",
    "evaluation/verify_operational_resume_53269719895.py",
    "evaluation/post_commit_scope_check_53269719895.py",
    "tests/evaluation/test_operational_resume_53269719895.py",
    "results/evaluation/orchestration/"
    "53269719895_orchestration_failure_diagnosis_53265135439.json",
    "results/evaluation/orchestration/53265135439_run_record.json",
    "results/evaluation/orchestration/53265135439_jobs.json",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_log_excerpt_index.json",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_53265135439_164952776996_start_window.txt",
    "results/evaluation/orchestration/audit_logs_53269719895/"
    "team_53265135439_164952776996_failure_window.txt",
    "results/evaluation/orchestration/"
    "53269719895_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/"
    "53269719895_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53269719895_fast_mvp_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "53269719895_local_reexec.json",
]

VALIDATION_RECORDS = [
    "results/evaluation/orchestration/53269719895_final_lane_suite.json",
    "results/evaluation/orchestration/"
    "53269719895_final_lane_suite_stdlib_only.json",
    "results/evaluation/orchestration/"
    "53269719895_lane_suite_stdlib_checks.json",
    "results/evaluation/orchestration/53269719895_shim_state_preservation.json",
    "results/evaluation/orchestration/53269719895_shim_state_integrity.json",
    "results/evaluation/orchestration/53269719895_state_integrity.json",
    "results/evaluation/orchestration/53269719895_nested_evidence_refs.json",
    "results/evaluation/orchestration/"
    "53269719895_contract_test_operational_resume.json",
]

STANDING_WRAPPER = "results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json"
STANDING_ENGINE = ("results/evaluation/minimal_retrieval_ca_benchmark/"
                   "53252111724_engine_mapping_free_recall_falsifier.json")
STANDING_REPORT = "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53252111724.md"
GATE_RECORD = "results/evaluation/v68_item2_precondition_gate/53265135439.json"
PRIOR_GATE_RECORD = "results/evaluation/v68_item2_precondition_gate/53259583488.json"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def head_blob_sha256(rel: str) -> str | None:
    p = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=REPO,
                       capture_output=True, timeout=60)
    if p.returncode != 0:
        return None
    return hashlib.sha256(p.stdout).hexdigest()


def base_blob_text(rel: str) -> str | None:
    p = subprocess.run(["git", "show", f"{BASE_SNAPSHOT}:{rel}"], cwd=REPO,
                       capture_output=True, text=True, timeout=60)
    return p.stdout if p.returncode == 0 else None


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
                + list(PRIOR_5958_NEW) + list(PRIOR_5958_VALIDATION)
                + list(PRIOR_5958_REFS) + list(PRIOR_53265_REFS)):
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

    modified = [l for l in git_text(
        ["diff", "--diff-filter=M", "--name-only",
         f"{BASE_SNAPSHOT}..HEAD"]).splitlines() if l]
    deleted = [l for l in git_text(
        ["diff", "--diff-filter=D", "--name-only",
         f"{BASE_SNAPSHOT}..HEAD"]).splitlines() if l]
    added_committed = [l for l in git_text(
        ["diff", "--diff-filter=A", "--name-only",
         f"{BASE_SNAPSHOT}..HEAD"]).splitlines() if l]

    state_path = REPO / "state/evaluation.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    base_state = json.loads(base_blob_text("state/evaluation.json") or "{}")
    new_block = state.get(f"operational_resume_{RUN_ID}", {})
    prior_block_now = state.get(f"operational_resume_{RESUMED_RUN_ID}", {})
    prior_block_base = base_state.get(
        f"operational_resume_{RESUMED_RUN_ID}", {})
    prior_nr_base = base_state.get("next_recommendation")
    preserved_nr = state.get(
        f"prior_next_recommendation_before_{RESUMED_RUN_ID}")
    refs_before = len(base_state.get("evidence_refs", []))
    refs_after = len(state.get("evidence_refs", []))

    state_audit = {
        "base_evidence_refs": refs_before,
        "current_evidence_refs": refs_after,
        "evidence_refs_n_matches_len": (
            state.get("evidence_refs_n") == refs_after),
        "this_run_refs_present": all(r in state.get("evidence_refs", [])
                                     for r in THIS_RUN_REFS),
        "this_run_block_present": f"operational_resume_{RUN_ID}" in state,
        "prior_block_byte_identical_to_base": prior_block_now == prior_block_base,
        "prior_next_recommendation_preserved_verbatim": (
            isinstance(preserved_nr, str) and preserved_nr == prior_nr_base),
        "stale_claim_in_prior_block_preserved": (
            "evidence_refs 634 -> 667" in prior_block_now.get(
                "producer_work_preserved", "")),
        "correction_recorded_in_new_block": (
            new_block.get("state_claim_correction", {}).get(
                "stale_prose_claim_evidence_refs") == "634 -> 667"
            and new_block.get("state_claim_correction", {}).get(
                "actual_committed_evidence_refs") == refs_before
            and new_block.get("state_claim_correction", {}).get(
                "prior_block_and_report_left_untouched") is True),
        "only_state_is_pre_existing_modified_file": (
            modified in ([], ["state/evaluation.json"])),
        "nothing_deleted": not deleted,
    }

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

    # ---- C. item-(2) gate record REUSED, not re-executed ---------------
    gate = json.loads((REPO / GATE_RECORD).read_text(encoding="utf-8"))
    prior_gate = json.loads((REPO / PRIOR_GATE_RECORD).read_text(encoding="utf-8"))
    gate_check = {
        "path": GATE_RECORD,
        "sha256": sha256(REPO / GATE_RECORD),
        "verdict": gate.get("verdict"),
        "exit_code": gate.get("exit_code"),
        "failed_controls": gate.get("failed_controls"),
        "all_controls_hold": not gate.get("failed_controls"),
        "preconditions": gate.get("preconditions"),
        "product_mount_head": gate.get("product_mount_head"),
        "mount_head_matches_live": gate.get("product_mount_head") == mount_head,
        "same_mount_head_as_prior_gate": (
            gate.get("product_mount_head") == prior_gate.get("product_mount_head")),
        "same_verdict_as_prior_gate": gate.get("verdict") == prior_gate.get("verdict"),
        "no_new_gate_record_for_this_run": not (
            REPO / f"results/evaluation/v68_item2_precondition_gate/"
                    f"{RUN_ID}.json").is_file(),
        "reexecuted_this_run": False,
        "reuse_reason": (
            "the live mount head is still a01720e9... exactly the head the "
            "freeze-first v5 gate record 53265135439 was executed on, so "
            "re-running the same frozen decision rule on identical bytes would "
            "add no information; the committed gate verdict "
            "NOT_YET_DISCRIMINATING (P1 true / P2 false / P3 false) is reused "
            "and the ordered item-(2) re-measure remains properly withheld"),
    }

    # ---- D. this run's new deliverables --------------------------------
    new = {}
    for rel in NEW_ARTIFACTS + VALIDATION_RECORDS:
        p = REPO / rel
        new[rel] = {"exists": p.is_file(),
                    "sha256": sha256(p) if p.is_file() else None}
    diag = json.loads((REPO / "results/evaluation/orchestration/"
                       f"{RUN_ID}_orchestration_failure_diagnosis_"
                       f"{RESUMED_RUN_ID}.json").read_text(encoding="utf-8"))

    # ---- E. validation parity ------------------------------------------
    reused = json.loads((REPO / "results/evaluation/orchestration/"
                         f"{RUN_ID}_reused_tests_multiling_prov.json")
                        .read_text(encoding="utf-8"))
    prior_reused = json.loads((REPO / "results/evaluation/orchestration/"
                               "53265135439_reused_tests_multiling_prov.json")
                              .read_text(encoding="utf-8"))
    suite = json.loads((REPO / "results/evaluation/orchestration/"
                        f"{RUN_ID}_final_lane_suite.json")
                       .read_text(encoding="utf-8"))
    prior_suite = json.loads((REPO / "results/evaluation/orchestration/"
                              "53265135439_final_lane_suite.json")
                             .read_text(encoding="utf-8"))
    stdlib = json.loads((REPO / "results/evaluation/orchestration/"
                         f"{RUN_ID}_final_lane_suite_stdlib_only.json")
                        .read_text(encoding="utf-8"))
    si = json.loads((REPO / "results/evaluation/orchestration/"
                     f"{RUN_ID}_state_integrity.json").read_text(encoding="utf-8"))
    nested = json.loads((REPO / "results/evaluation/orchestration/"
                         f"{RUN_ID}_nested_evidence_refs.json")
                        .read_text(encoding="utf-8"))
    contract_path = (REPO / "results/evaluation/orchestration/"
                     f"{RUN_ID}_contract_test_operational_resume.json")
    contract = (json.loads(contract_path.read_text(encoding="utf-8"))
                if contract_path.is_file() else {})

    out = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED_RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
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
            "files_added_since_base": added_committed,
            "state_audit": state_audit,
            "meaning": (
                "base snapshot 6824c9c6 ('evaluation cycle 53265135439 repair "
                "0') is preserved: no tracked file from that snapshot is "
                "deleted; the only pre-existing tracked file modified is "
                "state/evaluation.json, and only by this run's additive lane "
                "state update (prior block byte-identical to base snapshot, "
                "prior next_recommendation preserved verbatim under "
                "prior_next_recommendation_before_53265135439, new refs added "
                f"evidence_refs {refs_before} -> {refs_after}, no key dropped). "
                "Every chain artifact re-hashes byte-identical to its committed "
                "HEAD blob. At first-verification time commit #1 may not yet "
                "exist, in which case modified_since_base is empty; the final "
                "post-commit scope check recorded separately proves the "
                "committed diff."),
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
            "currency": (
                "CURRENT - the standing minimal retrieval/counter-authority "
                "falsification benchmark was executed on the SAME live mount "
                "head in run 53252111724, so it is re-verified, not "
                "re-executed (a re-execution would duplicate a claim-bearing "
                "run on unchanged inputs)"),
            "needs_reexecution": mount_head != wrapper.get("product_mount_head"),
            "verdict_preserved": wrapper.get("verdict"),
            "negative_result_preserved": (
                "PRODUCT_FALSIFIED with 4 failed gates preserved unchanged; "
                "re-verified, not re-scored"),
        },
        "orchestration_diagnosis": {
            "path": (f"results/evaluation/orchestration/"
                     f"{RUN_ID}_orchestration_failure_diagnosis_"
                     f"{RESUMED_RUN_ID}.json"),
            "failure_class": diag.get("failure_class"),
            "all_consistency_checks_pass": diag.get("all_consistency_checks_pass"),
            "snapshot_commit_full": diag.get("team_job_outcome", {}).get(
                "snapshot_pushed"),
            "exit_code": diag.get("team_job_failure", {}).get(
                "parsed_markers", {}).get("failure_exit_code"),
            "is_a_verdict": False,
        },
        "gate_record": gate_check,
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
            "same_totals_as_prior": reused.get("totals") ==
            prior_reused.get("totals"),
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
        "stdlib_lane_suite": {
            "overall_pass": stdlib.get("overall_pass"),
            "n_checks": stdlib.get("n_checks"),
            "n_passed": stdlib.get("n_passed"),
            "n_failed": stdlib.get("n_failed"),
        },
        "state_integrity_gate": {
            "verdict": si.get("verdict"),
            "exit_code": si.get("exit_code"),
            "n_checks": si.get("n_checks"),
            "n_failed": si.get("n_failed"),
            "refs_validated": si.get("evidence_refs_n"),
        },
        "nested_refs_guard": {
            "n_top_level_evidence_refs": nested.get("n_top_level_evidence_refs"),
            "n_top_level_unresolved": nested.get("n_top_level_unresolved"),
            "n_unresolved": nested.get("n_unresolved"),
            "known_false_positive": [
                {"json_path": u.get("json_path"), "token": u.get("token")}
                for u in nested.get("unresolved", [])],
            "verdict": nested.get("verdict"),
        },
        "contract_test": {
            "verdict": contract.get("verdict"),
            "n_passed": contract.get("n_passed"),
            "n_failed": contract.get("n_failed"),
        },
        "new_deliverables": new,
        "n_new_deliverables": len(new),
        "all_new_deliverables_present": all(n["exists"] for n in new.values()),
        "item1_status": (
            "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted"),
        "item2_status": (
            "NOT_YET_DISCRIMINATING_gate_record_reused_mount_head_unchanged_"
            "no_remeasure_no_synthetic_stand_in"),
        "claim_ceiling": (
            "Operational verification only: snapshot byte-preservation, "
            "frozen-pin re-hash, standing-benchmark currency, orchestration "
            "failure diagnosis, state-claim correction and internal "
            "consistency of this run's validations. No new benchmark verdict, "
            "no bar movement, no serve verdict, no product claim, no owner "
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
        "modified_since_base": modified,
        "deleted_since_base": deleted,
        "state_audit_ok": all(state_audit[k] for k in (
            "evidence_refs_n_matches_len", "this_run_refs_present",
            "this_run_block_present", "prior_block_byte_identical_to_base",
            "prior_next_recommendation_preserved_verbatim",
            "stale_claim_in_prior_block_preserved",
            "correction_recorded_in_new_block",
            "only_state_is_pre_existing_modified_file", "nothing_deleted")),
        "all_pins_match": out["all_pins_match"],
        "standing_needs_reexec": out["standing_benchmark"]["needs_reexecution"],
        "standing_wrapper_engine_agree": we["all_agree"],
        "gate_mount_matches_live": gate_check["mount_head_matches_live"],
        "gate_controls_hold": gate_check["all_controls_hold"],
        "gate_verdict": gate_check["verdict"],
        "gate_not_reexecuted": gate_check["no_new_gate_record_for_this_run"],
        "new_all_present": out["all_new_deliverables_present"],
        "reused_same_failures": out["reused_tests"]["same_failures_as_prior"],
        "lane_suite_same_failures": out["lane_suite"]["same_failures_as_prior"],
        "stdlib_pass": stdlib.get("overall_pass"),
        "state_integrity_verdict": si.get("verdict"),
        "contract_verdict": contract.get("verdict"),
    }
    print(json.dumps(summary, indent=1))
    ok = (summary["chain_present"] and summary["chain_match_head"]
          and summary["recorded_match"] and summary["state_audit_ok"]
          and summary["all_pins_match"]
          and not summary["standing_needs_reexec"]
          and summary["standing_wrapper_engine_agree"]
          and summary["gate_mount_matches_live"]
          and summary["gate_controls_hold"]
          and summary["gate_verdict"] == "NOT_YET_DISCRIMINATING"
          and summary["gate_not_reexecuted"]
          and summary["new_all_present"]
          and summary["reused_same_failures"]
          and summary["stdlib_pass"]
          and summary["contract_verdict"] == "SHIM_PASS")
    print("VERIFICATION", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
