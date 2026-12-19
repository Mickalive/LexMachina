#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable chain WITHOUT re-running any
measurement.

Checks:
  * the resumed snapshot commit c723d994 equals origin/cycle/core/evaluation/
    50446207151/team, its parent 8b3c3142 is the freeze-first commit authored
    by run 50446207151, and its base 07cefada is the snapshot of run 50445431646;
  * the prior operational-resume deliverable from run 50446207151
    (verification/final_checks 41/41 green, report, freeze/hypothesis, item2
    gate recheck, diagnosis, remediation, preserved-snapshot verification) is
    byte-identical;
  * earlier preserved deliverables (item1 correction report, item3
    falsification record, earlier resume verifications) remain byte-stable;
  * the four paths remediated by 50446207151 hold their restored original
    bytes and the four 07cefada post-edit byte streams remain preserved in the
    rehomed directory.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
CHAIN_PREV = "50445431646"
BASE_SNAPSHOT = "07cefada359bcc2115a2731b3b5714502cf416c4"
SNAPSHOT = "c723d99488496342dd8fc709d256074936e82db1"
SNAP_PARENT = "8b3c31421e67c048b8d2cd03653c7acba5af9f31"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
RESTORED = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}
POST_EDIT = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
}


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
    chk("snapshot_parent_is_freeze_first_commit_of_run",
        git("rev-parse", f"{SNAPSHOT}^").strip() == SNAP_PARENT
        and git("show", "-s", "--format=%s", SNAP_PARENT).strip().startswith(
            "freeze-first: evaluation operational resume 50446207151"),
        {"parent": git("rev-parse", f"{SNAPSHOT}^").strip(),
         "parent_subject": git("show", "-s", "--format=%s", SNAP_PARENT).strip()})

    # prior operational-resume deliverable 41/41 green and byte-identical
    ver_rel = "results/evaluation/operational_resume_50445431646/verification_50446207151.json"
    fin_rel = "results/evaluation/operational_resume_50445431646/final_checks_50446207151.json"
    ver = json.loads(node_at(SNAPSHOT, ver_rel) or b"{}")
    fin = json.loads(node_at(SNAPSHOT, fin_rel) or b"{}")
    chk("prior_resume_verification_41_green",
        ver.get("all_pass") is True and ver.get("n_checks") == 41
        and ver.get("n_failed") == 0 and ver.get("failed_checks") == []
        and len(ver.get("checks", [])) == 41
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and sha(REPO / ver_rel) == sha_at(SNAPSHOT, ver_rel),
        {"rel": ver_rel, "all_pass": ver.get("all_pass"),
         "n_checks": ver.get("n_checks"), "n_failed": ver.get("n_failed"),
         "sha256": sha(REPO / ver_rel)})
    chk("prior_resume_final_checks_41_green",
        fin.get("all_pass") is True and fin.get("n_checks") == 41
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

    psv_rel = (f"results/evaluation/operational_resume_50445431646/"
               f"preserved_snapshot_verification_50446207151.json")
    psv = json.loads(node_at(SNAPSHOT, psv_rel) or b"{}")
    chk("prior_resume_preserved_verification_9_green",
        psv.get("all_pass") is True and psv.get("n_checks") == 9
        and psv.get("n_failed") == 0 and psv.get("measurement_rerun") is False
        and all(c.get("ok") is True for c in psv.get("checks", []))
        and sha(REPO / psv_rel) == sha_at(SNAPSHOT, psv_rel),
        {"rel": psv_rel, "all_pass": psv.get("all_pass"),
         "n_checks": psv.get("n_checks"), "sha256": sha(REPO / psv_rel)})

    preserved = [
        "results/evaluation/operational_resume_50445431646/diagnosis.json",
        "results/evaluation/operational_resume_50445431646/diagnosis_50444199556.json",
        "results/evaluation/operational_resume_50445431646/snapshot_analysis_50446207151.json",
        "results/evaluation/operational_resume_50445431646/verification_50446207151.json",
        "results/evaluation/operational_resume_50445431646/final_checks_50446207151.json",
        "results/evaluation/operational_resume_50445431646/preserved_snapshot_verification_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item1_claim_reverification_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item2_gate_execution_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item2_claim_recheck_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item3_record_check_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item4_report_only_50446207151.json",
        "results/evaluation/operational_resume_50445431646/item5_no_rederivation_50446207151.json",
        "results/evaluation/operational_resume_50445431646/frozen_pins_50446207151.json",
        "results/evaluation/operational_resume_50445431646/append_only_remediation_50446207151.json",
        "reports/evaluation/OPERATIONAL_RESUME_50445431646_AUDIT_READY.md",
        "reports/evaluation/APPEND_ONLY_FREEZE_VIOLATION_CORRECTION_50445431646_v68.md",
        "evaluation/OPERATIONAL_RESUME_50446207151_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50446207151_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json",
        "reports/evaluation/OPERATIONAL_RESUME_50441026324_AUDIT_READY.md",
        "evaluation/OPERATIONAL_RESUME_50442435628_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50442435628_FREEZE_V1.json",
        "results/evaluation/v68_item2_precondition_gate/50442435628_recheck.json",
        "results/evaluation/v68_item2_precondition_gate/50441026324_recheck.json",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50441026324/verification_50442435628.json",
        "results/evaluation/operational_resume_50441026324/final_checks_50442435628.json",
        "results/evaluation/operational_resume_50439579123/verification_50441026324.json",
        "results/evaluation/operational_resume_50439579123/final_checks_50441026324.json",
        "results/evaluation/orchestration/50445431646_github_api_recheck/MANIFEST.json",
        "results/evaluation/orchestration/50444199556_github_api_recheck/MANIFEST.json",
        "results/evaluation/orchestration/50446207151_github_api/MANIFEST.json",
        "results/evaluation/operational_resume_50445431646/rehomed/REHOMED_PROVENANCE_07cefada.json",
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
        ok = snap_sha is not None and snap_sha == cur_sha
        if base_sha is not None:
            ok = ok and snap_sha == base_sha
        if not ok:
            mismatch.append(rel)
    chk("preserved_prior_resume_artifacts_byte_identical",
        not mismatch,
        {"n_checked": len(preserved), "mismatch": mismatch})

    diag = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/operational_resume_50445431646/diagnosis.json") or b"{}")
    snap_ver = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/operational_resume_50445431646/snapshot_analysis_50446207151.json") or b"{}")
    chk("prior_resume_diagnosis_and_delta_claims",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("produced_by_run_id") == "50446207151"
        and diag.get("diagnosed_run_id") == "50445431646"
        and diag.get("team_job_all_steps_success") is True
        and diag.get("integrate_skipped") is True
        and diag.get("resilience_success") is True
        and diag.get("no_audit_branch_on_origin") is True
        and diag.get("no_audit_gate_authored") is True
        and (diag.get("audit_step5") or {}).get("conclusion") == "failure"
        and (diag.get("audit_step5") or {}).get("audit_steps_6_and_7_skipped") is True
        and snap_ver.get("delta_path_count") == 4
        and snap_ver.get("out_of_lane_paths") == []
        and snap_ver.get("frozen_bar_touch_paths") == []
        and snap_ver.get("audit_scope_writes") == []
        and (snap_ver.get("state") or {}).get("twins_byte_identical") is True
        and snap_ver.get("claim_bearing_integrity", {}).get(
            "remediation_all_ok") is True,
        {"diagnosis_verdict": diag.get("verdict"),
         "produced_by_run_id": diag.get("produced_by_run_id"),
         "snapshot_delta": snap_ver.get("delta_path_count")})

    rep_rel = "reports/evaluation/OPERATIONAL_RESUME_50445431646_AUDIT_READY.md"
    rep_txt = (node_at(SNAPSHOT, rep_rel) or b"").decode("utf-8")
    chk("prior_resume_report_carries_key_claims",
        all(t in rep_txt for t in (
            "50446207151", "50445431646",
            "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
            "NOT_YET_DISCRIMINATING", "PENDING_INDEPENDENT_AUDIT",
            "NAMED CORRECTION OF RECORD", "40258497460",
            "no_serve_verdict_issued")),
        {"report_sha256": sha_at(SNAPSHOT, rep_rel)})

    gate_rec = json.loads(node_at(
        SNAPSHOT,
        "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json") or b"{}")
    chk("prior_resume_item2_recheck_preserved",
        gate_rec.get("verdict") == "NOT_YET_DISCRIMINATING"
        and gate_rec.get("preconditions", {}).get(
            "P1_rejection_incumbent_leg_landed") is True
        and gate_rec.get("preconditions", {}).get(
            "P2_full_flagship_family_regenerated") is False
        and gate_rec.get("preconditions", {}).get(
            "P3_packet_of_record_non_vacuous") is False
        and sha(REPO / "results/evaluation/v68_item2_precondition_gate/50446207151_recheck.json")
            == "fc16e069ee6392e6ccbba94be8835f2381c9ac59ccff05fea4f75008397e9b2e",
        {"verdict": gate_rec.get("verdict"),
         "preconditions": gate_rec.get("preconditions")})

    # F-3B remediation integrity: restored canonical files + rehomed bytes
    rem_rel = ("results/evaluation/operational_resume_50445431646/"
               "append_only_remediation_50446207151.json")
    rem = json.loads(node_at(SNAPSHOT, rem_rel) or b"{}")
    rec_ok = (rem.get("disposition") == "F3B_RESTORE_AND_REHOME"
              and rem.get("any_deletion") is False
              and len(rem.get("records") or {}) == 4)
    rec_detail = {}
    for path, target in (rem.get("records") or {}).items():
        wt = REPO / path
        reh = REPO / target["rehomed_path"]
        ok = (wt.is_file() and sha(wt) == target["restored_sha256"]
              and sha(wt) == RESTORED.get(path)
              and reh.is_file() and sha(reh) == target["post_edit_sha256"]
              and sha(reh) == POST_EDIT.get(path)
              and target.get("deleted") is False)
        rec_detail[path] = {"ok": ok,
                            "worktree_sha256": sha(wt) if wt.is_file() else None,
                            "rehomed_sha256": sha(reh) if reh.is_file() else None}
        rec_ok = rec_ok and ok
    chk("append_only_remediation_restore_and_rehome_verified",
        rec_ok and len(rec_detail) == 4,
        {"n_records": len(rec_detail), "detail": rec_detail})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-preserved-snapshot-verification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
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
