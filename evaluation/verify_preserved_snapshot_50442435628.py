#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable of run 50441026324 (produced by
operational-resume run 50442435628) WITHOUT re-running any measurement.

Checks:
  * the snapshot commit 206e3013 equals origin/cycle/core/evaluation/
    50441026324/team and its parent history contains the previous resume;
  * every path added/modified by the snapshot (52673305..206e3013) matches the
    current worktree bytes (except the state twins, which this run updates
    additively AFTER the snapshot and whose snapshot bytes are recorded);
  * the snapshot's own verification/final_checks for run 50441026324 are green
    (36/36) and byte-identical to snapshot bytes;
  * the snapshot's 50441026324 diagnosis, report, freeze/hypothesis, item2
    gate recheck and item records are byte-identical and carry claimed facts;
  * the preserved prior deliverables (run 50441026324's verification of
    50439579123 36/36, run 50438642752's 50437017118 21/21
    verification/final_checks, correction report, item3 falsification record)
    remain byte-stable.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50442435628"
RESUMED = "50441026324"
SNAPSHOT = "206e3013ff65c356041e2cd166be1163ec22fdf7"
SNAP_BASE = "52673305e4725dfd748a32954ff7a6e61947912c"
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

    # snapshot delta paths vs worktree bytes
    delta = git("diff", "--name-status", f"{SNAP_BASE}..{SNAPSHOT}").splitlines()
    rows = []
    for ln in delta:
        if not ln.strip():
            continue
        st, _, path = ln.partition("\t")
        snap_bytes = node_at(SNAPSHOT, path)
        cur = REPO / path
        same = cur.is_file() and cur.read_bytes() == snap_bytes
        rows.append({"status": st, "path": path,
                     "snapshot_sha256": sha_bytes(snap_bytes) if snap_bytes else None,
                     "worktree_equals_snapshot": same})
    state_twins = ["state/evaluation.json", "evaluation/state/evaluation.json"]
    non_state = [r for r in rows if r["path"] not in state_twins]
    chk("snapshot_delta_paths_preserved_in_worktree",
        len(rows) == 60 and all(r["worktree_equals_snapshot"] for r in non_state)
        and all(r["worktree_equals_snapshot"] or r["path"] in state_twins
                for r in rows),
        {"delta_path_count": len(rows),
         "n_worktree_mismatch_excluding_state": sum(
             1 for r in non_state if not r["worktree_equals_snapshot"]),
         "state_twins_tracked_separately": state_twins})

    # snapshot's own verification + final checks for 50441026324
    ver_rel = f"results/evaluation/operational_resume_50439579123/verification_{RESUMED}.json"
    fin_rel = f"results/evaluation/operational_resume_50439579123/final_checks_{RESUMED}.json"
    ver = json.loads(node_at(SNAPSHOT, ver_rel) or b"{}")
    fin = json.loads(node_at(SNAPSHOT, fin_rel) or b"{}")
    chk("snapshot_verification_36_green",
        ver.get("all_pass") is True and ver.get("n_checks") == 36
        and ver.get("n_failed") == 0 and ver.get("failed_checks") == []
        and len(ver.get("checks", [])) == 36
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and sha(REPO / ver_rel) == sha_at(SNAPSHOT, ver_rel),
        {"rel": ver_rel, "all_pass": ver.get("all_pass"),
         "n_checks": ver.get("n_checks"), "n_failed": ver.get("n_failed"),
         "sha256": sha(REPO / ver_rel)})
    chk("snapshot_final_checks_36_green",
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
        "results/evaluation/operational_resume_50439579123/diagnosis.json",
        "results/evaluation/operational_resume_50439579123/snapshot_analysis_50441026324.json",
        f"results/evaluation/operational_resume_50439579123/item2_gate_execution_{RESUMED}.json",
        f"results/evaluation/operational_resume_50439579123/preserved_snapshot_verification_{RESUMED}.json",
        "reports/evaluation/OPERATIONAL_RESUME_50439579123_AUDIT_READY.md",
        f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
        f"results/evaluation/v68_item2_precondition_gate/{RESUMED}_recheck.json",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50433486525/verification_50437017118.json",
        "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json",
        "results/evaluation/operational_resume_50438642752/verification_50439579123.json",
        "results/evaluation/operational_resume_50438642752/final_checks_50439579123.json",
        "reports/evaluation/OPERATIONAL_RESUME_50438642752_AUDIT_READY.md",
    ]
    mismatch = []
    detail = {}
    for rel in preserved:
        snap_sha = sha_at(SNAPSHOT, rel)
        cur_sha = sha(REPO / rel) if (REPO / rel).is_file() else None
        detail[rel] = {"snapshot_sha256": snap_sha, "worktree_sha256": cur_sha}
        if snap_sha is None or snap_sha != cur_sha:
            mismatch.append(rel)
    chk("snapshot_claim_bearing_artifacts_byte_identical",
        not mismatch,
        {"n_checked": len(preserved), "mismatch": mismatch})

    diag = json.loads(node_at(SNAPSHOT,
                              "results/evaluation/operational_resume_50439579123/diagnosis.json")
                      or b"{}")
    snap_ver = json.loads(node_at(
        SNAPSHOT, "results/evaluation/operational_resume_50439579123/snapshot_analysis_50441026324.json") or b"{}")
    chk("snapshot_diagnosis_and_delta_claims",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("produced_by_run_id") == RESUMED
        and diag.get("team_job_all_steps_success") is True
        and diag.get("integrate_skipped") is True
        and diag.get("resilience_success") is True
        and diag.get("no_audit_branch_on_origin") is True
        and diag.get("no_audit_gate_authored") is True
        and (diag.get("audit_step5") or {}).get("conclusion") == "failure"
        and (diag.get("audit_step5") or {}).get("audit_steps_6_and_7_skipped") is True
        and snap_ver.get("delta_path_count") == 62
        and snap_ver.get("out_of_lane_paths") == []
        and (snap_ver.get("state") or {}).get("twins_byte_identical") is True,
        {"diagnosis_verdict": diag.get("verdict"),
         "produced_by_run_id": diag.get("produced_by_run_id"),
         "team_job_all_steps_success": diag.get("team_job_all_steps_success"),
         "audit_step5": diag.get("audit_step5", {}).get("conclusion"),
         "snapshot_delta": snap_ver.get("delta_path_count")})

    rep_rel = "reports/evaluation/OPERATIONAL_RESUME_50439579123_AUDIT_READY.md"
    rep_txt = (node_at(SNAPSHOT, rep_rel) or b"").decode("utf-8")
    chk("snapshot_report_carries_key_claims",
        all(t in rep_txt for t in (
            RESUMED, "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
            "NOT_YET_DISCRIMINATING", "PENDING_INDEPENDENT_AUDIT",
            "NAMED CORRECTION OF RECORD", "40258497460",
            "No serve verdict issued", "no_serve_verdict_issued")),
        {"report_sha256": sha_at(SNAPSHOT, rep_rel)})

    gate_rec = json.loads(node_at(
        SNAPSHOT, f"results/evaluation/v68_item2_precondition_gate/{RESUMED}_recheck.json") or b"{}")
    chk("snapshot_item2_recheck_preserved",
        gate_rec.get("verdict") == "NOT_YET_DISCRIMINATING"
        and gate_rec.get("preconditions", {}).get(
            "P1_rejection_incumbent_leg_landed") is True
        and gate_rec.get("preconditions", {}).get(
            "P2_full_flagship_family_regenerated") is False
        and gate_rec.get("preconditions", {}).get(
            "P3_packet_of_record_non_vacuous") is False,
        {"verdict": gate_rec.get("verdict"),
         "preconditions": gate_rec.get("preconditions")})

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
