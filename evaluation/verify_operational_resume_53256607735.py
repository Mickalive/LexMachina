#!/usr/bin/env python3
"""Operational-resume verification for evaluation run 53256607735.

Resumes the persisted producer snapshot of run 53255817062 (commit 2f1437ae),
whose team job completed all 10 workflow steps and whose independent audit job
failed before issuing a verdict (job 164925141025, step 5, 16 s).  This
instrument verifies already-committed deliverables, proves they match their
committed HEAD blobs, and re-hashes frozen pins; it performs no new benchmark
measurement, edits no frozen bar/rubric/threshold/verdict, and runs no
universal-174k benchmark.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53256607735"
RESUMED_RUN_ID = "53255817062"
OUT = (REPO / "results/evaluation/operational_resume_53256607735/"
       "deliverable_verification_53256607735.json")
MOUNT = Path("/tmp/lex_accepted/product")

# All artifacts of the prior resume chain verified by run 53255817062 (49)
# plus every artifact added by run 53255817062 itself (22) = 71.
ARTIFACTS = [
    "evaluation/diagnose_orchestration_53254848073.py",
    "evaluation/run_reused_multiling_prov_tests_53253859913.py",
    "evaluation/run_reused_multiling_prov_tests_53254848073.py",
    "evaluation/state_update_53254848073.py",
    "evaluation/verify_operational_resume_53253859913.py",
    "evaluation/verify_operational_resume_53254848073.py",
    "reports/evaluation/OPERATIONAL_RESUME_53252111724_AUDIT_READY_53252862134.md",
    "reports/evaluation/OPERATIONAL_RESUME_53252862134_AUDIT_READY_53253859913.md",
    "reports/evaluation/OPERATIONAL_RESUME_53253859913_AUDIT_READY_53254848073.md",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53252111724.md",
    "results/evaluation/disclosure_provenance_crosscheck/53253859913_local_reexec.json",
    "results/evaluation/disclosure_provenance_crosscheck/53254848073_local_reexec.json",
    "results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json",
    "results/evaluation/minimal_retrieval_ca_benchmark/53252111724_engine_mapping_free_recall_falsifier.json",
    "results/evaluation/operational_resume_53253859913/53253859913_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53253859913/deliverable_verification_53253859913.json",
    "results/evaluation/operational_resume_53253859913/nested_ref_correction_53252111724.json",
    "results/evaluation/operational_resume_53253859913/orchestration_failure_diagnosis_53252862134.json",
    "results/evaluation/operational_resume_53253859913/run_53252862134.json",
    "results/evaluation/operational_resume_53253859913/run_53252862134_jobs.json",
    "results/evaluation/operational_resume_53253859913/state_update_53253859913.json",
    "results/evaluation/operational_resume_53253859913/summary_53253859913.json",
    "results/evaluation/operational_resume_53254848073/53254848073_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53254848073/audit_annotations_164919837084.json",
    "results/evaluation/operational_resume_53254848073/deliverable_verification_53254848073.json",
    "results/evaluation/operational_resume_53254848073/orchestration_failure_diagnosis_53253859913.json",
    "results/evaluation/operational_resume_53254848073/rest_capture_meta_53253859913.json",
    "results/evaluation/operational_resume_53254848073/run_53253859913.json",
    "results/evaluation/operational_resume_53254848073/run_53253859913_jobs.json",
    "results/evaluation/operational_resume_53254848073/state_update_53254848073.json",
    "results/evaluation/operational_resume_53254848073/summary_53254848073.json",
    "results/evaluation/orchestration/53252862134_resume_diagnosis.json",
    "results/evaluation/orchestration/53252862134_shim_state_integrity.json",
    "results/evaluation/orchestration/53252862134_shim_state_preservation.json",
    "results/evaluation/orchestration/53252862134_state_integrity.json",
    "results/evaluation/orchestration/53253859913_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53253859913_final_lane_suite.json",
    "results/evaluation/orchestration/53253859913_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53253859913_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53253859913_shim_state_integrity.json",
    "results/evaluation/orchestration/53253859913_shim_state_preservation.json",
    "results/evaluation/orchestration/53253859913_state_integrity.json",
    "results/evaluation/orchestration/53254848073_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53254848073_final_lane_suite.json",
    "results/evaluation/orchestration/53254848073_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53254848073_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53254848073_shim_state_integrity.json",
    "results/evaluation/orchestration/53254848073_shim_state_preservation.json",
    "results/evaluation/orchestration/53254848073_state_integrity.json",
    "evaluation/diagnose_orchestration_53255817062.py",
    "evaluation/state_update_53255817062.py",
    "evaluation/run_reused_multiling_prov_tests_53255817062.py",
    "evaluation/verify_operational_resume_53255817062.py",
    "results/evaluation/operational_resume_53255817062/run_53254848073.json",
    "results/evaluation/operational_resume_53255817062/run_53254848073_jobs.json",
    "results/evaluation/operational_resume_53255817062/audit_annotations_164922965281.json",
    "results/evaluation/operational_resume_53255817062/rest_capture_meta_53254848073.json",
    "results/evaluation/operational_resume_53255817062/orchestration_failure_diagnosis_53254848073.json",
    "results/evaluation/operational_resume_53255817062/deliverable_verification_53255817062.json",
    "results/evaluation/operational_resume_53255817062/53255817062_nested_evidence_refs.json",
    "results/evaluation/operational_resume_53255817062/state_update_53255817062.json",
    "results/evaluation/operational_resume_53255817062/summary_53255817062.json",
    "results/evaluation/orchestration/53255817062_state_integrity.json",
    "results/evaluation/orchestration/53255817062_shim_state_preservation.json",
    "results/evaluation/orchestration/53255817062_shim_state_integrity.json",
    "results/evaluation/orchestration/53255817062_final_lane_suite.json",
    "results/evaluation/orchestration/53255817062_reused_tests_multiling_prov.json",
    "results/evaluation/orchestration/53255817062_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53255817062_fast_mvp_pytest_shim.json",
    "results/evaluation/disclosure_provenance_crosscheck/53255817062_local_reexec.json",
    "reports/evaluation/OPERATIONAL_RESUME_53254848073_AUDIT_READY_53255817062.md",
]

RECORDED_SHA = {
    "results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json":
        "75e4ed978e9a60a1943b1d589609040fb167e74bc76742843062e5ea167eaf2f",
    "results/evaluation/minimal_retrieval_ca_benchmark/53252111724_engine_mapping_free_recall_falsifier.json":
        "5872e85d01ca00060100b37665cefd675fa3b732f3e817d41ba00c94d601caf9",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53252111724.md":
        "760cb4cd81eea21e173faaa39ee1db633cba8ebc5252c45116c005d4216bf81f",
}

PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py":
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json":
        "54056440bc11c38b9427115d11d06dde10a5743646704ffaec34417faab52b96",
    "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json":
        "6b8f6c8844e576f478079c2099909a3637ab821bfa81389328e0cbaaee32668d",
    "MOUNT:results/product/offline_slice/20261024T142517Z/rent-default.bundle.json":
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
}

ARTIFACTS_WRAPPER = "results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json"
ARTIFACTS_ENGINE = ("results/evaluation/minimal_retrieval_ca_benchmark/"
                    "53252111724_engine_mapping_free_recall_falsifier.json")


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
    subject = git_text(["log", "-1", "--format=%s"])

    artifacts = {}
    for rel in ARTIFACTS:
        p = REPO / rel
        rec = {
            "exists": p.is_file(),
            "bytes": p.stat().st_size if p.is_file() else None,
            "sha256": sha256(p) if p.is_file() else None,
            "head_blob_sha256": head_blob_sha256(rel),
        }
        rec["matches_head_blob"] = (
            rec["sha256"] is not None and rec["sha256"] == rec["head_blob_sha256"])
        if rel in RECORDED_SHA:
            rec["recorded_sha256"] = RECORDED_SHA[rel]
            rec["matches_recorded"] = rec["sha256"] == RECORDED_SHA[rel]
        artifacts[rel] = rec

    pins = {}
    for rel, expected in PINS.items():
        if rel.startswith("MOUNT:"):
            p = MOUNT / rel.split(":", 1)[1]
            surface = "product mount /tmp/lex_accepted/product"
        else:
            p = REPO / rel
            surface = "this worktree"
        actual = sha256(p) if p.is_file() else None
        pins[rel] = {
            "expected": expected,
            "actual": actual,
            "match": actual == expected,
            "surface": surface,
        }

    wrapper = json.loads((REPO / ARTIFACTS_WRAPPER).read_text(encoding="utf-8"))
    engine = json.loads((REPO / ARTIFACTS_ENGINE).read_text(encoding="utf-8"))
    keys = ("run_id", "exit_code", "verdict", "n_gates", "n_passed",
            "n_failed", "n_reported", "n_questions_measured", "input_drift",
            "product_mount_head", "human_gate_ready", "machine_gate_ready",
            "packet_admitted", "no_174k_benchmark_rerun")
    wrapper_engine = {
        k: {"wrapper": wrapper.get(k), "engine": engine.get(k),
            "agree": wrapper.get(k) == engine.get(k)}
        for k in keys
    }
    wrapper_engine["failed_gates_identical"] = (
        [g.get("gate") for g in wrapper.get("failed_gates", [])] ==
        [g.get("gate") for g in engine.get("failed_gates", [])])
    wrapper_engine["all_agree"] = (
        all(v["agree"] for v in wrapper_engine.values() if isinstance(v, dict))
        and wrapper_engine["failed_gates_identical"])

    mount_head = None
    try:
        mount_head = subprocess.run(
            ["git", "-C", str(MOUNT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        pass

    out = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED_RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_commit": head,
        "snapshot_subject": subject,
        "artifacts": artifacts,
        "n_artifacts": len(artifacts),
        "all_artifacts_present": all(a["exists"] for a in artifacts.values()),
        "all_artifacts_match_head_blobs": all(
            a["matches_head_blob"] for a in artifacts.values()),
        "all_recorded_hashes_match": all(
            a.get("matches_recorded", True) for a in artifacts.values()),
        "frozen_pin_rehash": pins,
        "all_pins_match": all(p["match"] for p in pins.values()),
        "wrapper_engine_consistency": wrapper_engine,
        "product_mount_head_observed": mount_head,
        "product_mount_head_matches_wrapper":
            mount_head == wrapper.get("product_mount_head"),
        "item1_status": "DISCHARGED_report_only_correction_of_record_preserved_not_reexecuted",
        "item2_status":
            "NOT_YET_DISCRIMINATING_product_precondition_not_met_no_remeasure",
        "claim_ceiling": (
            "Operational verification of already-committed deliverables, HEAD-blob "
            "byte identity and frozen-pin re-hash only; no new benchmark verdict, no "
            "bar movement, no serve verdict, no product claim, no owner decision, no "
            "174k benchmark rerun."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in (
        "n_artifacts", "all_artifacts_present",
        "all_artifacts_match_head_blobs", "all_recorded_hashes_match",
        "all_pins_match", "product_mount_head_observed",
        "product_mount_head_matches_wrapper", "snapshot_commit")}, indent=1))
    print("wrapper_engine_all_agree", wrapper_engine["all_agree"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
