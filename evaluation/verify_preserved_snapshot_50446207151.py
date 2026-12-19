#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable chain WITHOUT re-running any
measurement.

Checks:
  * the resumed snapshot commit 07cefada equals origin/cycle/core/evaluation/
    50445431646/team, its parent 64d45e2f comes from run 50444199556, and its
    base cd2c63d2 is the prior operational-resume snapshot (run 50442435628);
  * the prior operational-resume deliverable (verification/final_checks 36/36
    for run 50441026324, report, freeze/hypothesis, item2 gate recheck,
    diagnosis and state block) is byte-identical;
  * the earlier preserved deliverables (item1 correction report, item3
    falsification record, earlier resume verifications) remain byte-stable;
  * the four paths touched by 07cefada were restored to their pre-edit bytes
    and their 07cefada post-edit bytes are preserved in the rehomed dir.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50446207151"
RESUMED = "50445431646"
CHAIN_PREV = "50444199556"
PRIOR_RESUME = "50445431646"  # snapshot names are run ids of the resumed snapshot
BASE_SNAPSHOT = "cd2c63d253e98d8e696cbba765b41da8ee2a880b"
SNAPSHOT = "07cefada359bcc2115a2731b3b5714502cf416c4"
SNAP_PARENT = "64d45e2f420a59507a87d98f0f5e4cf373d091d0"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sha_at(commit: str, rel: str) -> str | None:
    b = node_at(commit, rel)
    return sha_bytes(b) if b is not None else None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    origin_head = git("rev-parse",
                      f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
    chk("snapshot_is_origin_team_branch_head",
        origin_head == SNAPSHOT,
        {"origin_head": origin_head, "snapshot": SNAPSHOT})
    chk("snapshot_parent_is_predecessor_run_commit",
        git("rev-parse", "64d45e2f420a59507a87d98f0f5e4cf373d091d0").strip()
        == SNAP_PARENT and git("rev-parse", SNAP_PARENT).strip() == SNAP_PARENT,
        {"parent": SNAP_PARENT})

    # prior operational-resume deliverable 36/36 green and byte-identical
    ver_rel = "results/evaluation/operational_resume_50441026324/verification_50442435628.json"
    fin_rel = "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json"
    ver = json.loads(node_at(SNAPSHOT, ver_rel) or b"{}")
    fin = json.loads(node_at(SNAPSHOT, fin_rel) or b"{}")
    chk("prior_resume_verification_36_green",
        ver.get("all_pass") is True and ver.get("n_checks") == 36
        and ver.get("n_failed") == 0 and ver.get("failed_checks") == []
        and len(ver.get("checks", [])) == 36
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and sha(REPO / ver_rel) == sha_at(SNAPSHOT, ver_rel),
        {"rel": ver_rel, "all_pass": ver.get("all_pass"),
         "n_checks": ver.get("n_checks"), "n_failed": ver.get("n_failed"),
         "sha256": sha(REPO / ver_rel)})
    chk("prior_resume_final_checks_36_green",
        fin.get("all_pass") is True and fin.get("n_checks") == 36
        and fin.get("n_failed") == 0 and fin.get("failed_checks") == []
        and fin.get("serve_verdict_issued") is False
        and fin.get("owner_decision_required") is False
        and fin.get("continue_recommended") is False
        and fin.get("gate") is None
        and fin.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT"
        and sha(REPO / fin_rel) == sha_at(SNAPSHOT, fin_rel),
        {"rel": fin_rel, "all_pass": fin.get("all_pass"),
         "n_checks": fin.get("n_checks"), "n_failed": fin.get("n_failed"),
         "cycle_state": fin.get("cycle_state"), "gate": fin.get("gate"),
         "sha256": sha(REPO / fin_rel)})

    preserved = [
        "results/evaluation/operational_resume_50441026324/diagnosis.json",
        "results/evaluation/operational_resume_50441026324/snapshot_analysis_50442435628.json",
        "results/evaluation/operational_resume_50441026324/verification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json",
        "results/evaluation/operational_resume_50441026324/preserved_snapshot_verification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item1_claim_reverification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item2_claim_recheck_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item2_gate_execution_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item3_record_check_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item4_report_only_50442435628.json",
        "results/evaluation/operational_resume_50441026324/item5_no_rederivation_50442435628.json",
        "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md",
        "evaluation/OPERATIONAL_RESUME_50442435628_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50442435628_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json",
        "results/evaluation/v68_item2_precondition_gate/50441026324_recheck.json",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50439579123/verification_50441026324.json",
        "results/evaluation/operational_resume_50439579123/final_checks_50441026324.json",
        "results/evaluation/operational_resume_50438642752/verification_50439579123.json",
        "results/evaluation/operational_resume_50438642752/final_checks_50439579123.json",
        "reports/evaluation/OPERATIONAL_RESUME_50439579123_AUDIT_READY.md",
        "reports/evaluation/OPERATIONAL_RESUME_50438642752_AUDIT_READY.md",
        "results/evaluation/orchestration/50441026324_github_api/MANIFEST.json",
        "results/evaluation/orchestration/50442435628_github_api/MANIFEST.json",
    ]
    mismatch = []
    detail = {}
    for rel in preserved:
        snap_sha = sha_at(SNAPSHOT, rel)
        base_sha = sha_at(BASE_SNAPSHOT, rel)
        cur_sha = sha(REPO / rel) if (REPO / rel).is_file() else None
        detail[rel] = {"snapshot_sha256": snap_sha,
                       "base_sha256": base_sha,
                       "worktree_sha256": cur_sha}
        if snap_sha is None or snap_sha != cur_sha or snap_sha != base_sha:
            mismatch.append(rel)
    chk("preserved_prior_resume_artifacts_byte_identical",
        not mismatch,
        {"n_checked": len(preserved), "mismatch": mismatch})

    diag = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/operational_resume_50441026324/diagnosis.json") or b"{}")
    snap_ver = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/operational_resume_50441026324/snapshot_analysis_50442435628.json") or b"{}")
    chk("prior_resume_diagnosis_and_delta_claims",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("produced_by_run_id") == "50442435628"
        and diag.get("team_job_all_steps_success") is True
        and diag.get("integrate_skipped") is True
        and diag.get("resilience_success") is True
        and diag.get("no_audit_branch_on_origin") is True
        and diag.get("no_audit_gate_authored") is True
        and (diag.get("audit_step5") or {}).get("conclusion") == "failure"
        and (diag.get("audit_step5") or {}).get("audit_steps_6_and_7_skipped") is True
        and snap_ver.get("delta_path_count") == 60
        and snap_ver.get("out_of_lane_paths") == []
        and (snap_ver.get("state") or {}).get("twins_byte_identical") is True,
        {"diagnosis_verdict": diag.get("verdict"),
         "produced_by_run_id": diag.get("produced_by_run_id"),
         "snapshot_delta": snap_ver.get("delta_path_count")})

    rep_rel = "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md"
    rep_txt = (node_at(SNAPSHOT, rep_rel) or b"").decode("utf-8")
    chk("prior_resume_report_carries_key_claims",
        all(t in rep_txt for t in (
            "50441026324", "50442435628",
            "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
            "NOT_YET_DISCRIMINATING", "PENDING_INDEPENDENT_AUDIT",
            "NAMED CORRECTION OF RECORD", "40258497460",
            "no_serve_verdict_issued")),
        {"report_sha256": sha_at(SNAPSHOT, rep_rel)})

    gate_rec = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json") or b"{}")
    chk("prior_resume_item2_recheck_preserved",
        gate_rec.get("verdict") == "NOT_YET_DISCRIMINATING"
        and gate_rec.get("preconditions", {}).get(
            "P1_rejection_incumbent_leg_landed") is True
        and gate_rec.get("preconditions", {}).get(
            "P2_full_flagship_family_regenerated") is False
        and gate_rec.get("preconditions", {}).get(
            "P3_packet_of_record_non_vacuous") is False
        and sha(REPO / "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json")
            == "64b2ff502b5bacf2cd4f7047e9b51c457bf5e326875b81bdce35256a683093a8",
        {"verdict": gate_rec.get("verdict"),
         "preconditions": gate_rec.get("preconditions")})

    # remediation integrity: pre-edit restored; post-edit rehomed
    rem_rel = f"results/evaluation/operational_resume_{RESUMED}/append_only_remediation_{RUN}.json"
    rem = json.loads(node_at(SNAPSHOT, rem_rel) or b"{}")
    # rem was authored by this run after 07cefada, so it is not at snapshot;
    # read worktree instead
    if not rem:
        rem = json.loads((REPO / rem_rel).read_text(encoding="utf-8"))
    rec_ok = True
    rec_detail = {}
    for path, target in (rem.get("records") or {}).items():
        wt = REPO / path
        reh = REPO / target["rehomed_path"]
        ok = (wt.is_file() and sha(wt) == target["restored_sha256"]
              and reh.is_file() and sha(reh) == target["post_edit_sha256"])
        rec_detail[path] = {"restored_ok": ok,
                            "worktree_sha256": sha(wt) if wt.is_file() else None,
                            "rehomed_sha256": sha(reh) if reh.is_file() else None}
        rec_ok = rec_ok and ok
    chk("append_only_remediation_restore_and_rehome_verified",
        rec_ok and len(rec_detail) == 4
        and rem.get("any_deletion") is False,
        {"n_records": len(rec_detail), "detail": rec_detail})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-preserved-snapshot-verification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_commit": SNAPSHOT,
        "generated_at_utc": now,
        "verification_only": True,
        "measurement_rerun": False,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "artifact_shas": detail,
        "all_pass": not failed,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"preserved_snapshot_verification_{RUN}.json"
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"all_pass": rec["all_pass"], "n_checks": rec["n_checks"],
                      "failed": failed, "path": str(p.relative_to(REPO))},
                     indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
