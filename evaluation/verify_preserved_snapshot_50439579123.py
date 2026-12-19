#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable of run 50438642752 (produced by
operational-resume run 50439579123) WITHOUT re-running any measurement.

Checks:
  * the snapshot's summary preserved_pack_index (16 entries) matches current
    bytes and snapshot bytes (sha256 + size);
  * the preserved 21/21 verification and final_checks records are green and
    internally consistent (all checks ok, failed list empty);
  * the snapshot's own 50437017118 diagnosis/report/summary/run_record remain
    byte-identical to snapshot bytes and carry the claimed verdict/flags;
  * the historical no_serve_verdict_issued=false contradiction is preserved
    byte-exact and recorded as superseded (authoritative: no serve verdict);
  * the snapshot's 5 added evidence files exist and are unchanged.

Writes results/evaluation/operational_resume_50438642752/
preserved_snapshot_verification_50439579123.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
SNAPSHOT = "cf93415551312c927df78bd5406d1b12cad70fba"
SNAPSHOT_PARENT = "bf00525bb925522bf7286d1c0d51a01b81ee6da9"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def sha_at(commit: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return sha_bytes(r.stdout) if r.returncode == 0 else None


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    snap_summary_rel = "results/evaluation/operational_resume_50437017118/summary.json"
    snap_summary = json.loads(node_at(SNAPSHOT, snap_summary_rel))
    pack = snap_summary["preserved_pack_index"]
    pack_results = []
    for e in pack:
        p = REPO / e["path"]
        ok = (p.is_file() and sha(p) == e["sha256"]
              and p.stat().st_size == e["bytes"]
              and sha_at(SNAPSHOT, e["path"]) == e["sha256"])
        pack_results.append({"path": e["path"], "ok": ok,
                             "expected_sha256": e["sha256"],
                             "observed_sha256": sha(p) if p.is_file() else None,
                             "expected_bytes": e["bytes"],
                             "observed_bytes": p.stat().st_size if p.is_file() else None})
    chk("preserved_pack_index_16_all_match",
        len(pack) == 16 and all(r["ok"] for r in pack_results),
        {"n": len(pack), "n_bad": sum(1 for r in pack_results if not r["ok"]),
         "entries": pack_results})

    ver_rel = snap_summary["snapshot_verification_preserved"]["source"]
    fin_rel = snap_summary["snapshot_final_checks_preserved"]["source"]
    ver = json.loads(node_at(SNAPSHOT, ver_rel))
    fin = json.loads(node_at(SNAPSHOT, fin_rel))
    chk("preserved_verification_21_green",
        ver.get("all_pass") is True and ver.get("n_checks") == 21
        and ver.get("n_failed") == 0
        and len(ver.get("checks", [])) == 21
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and sha(REPO / ver_rel) == sha_at(SNAPSHOT, ver_rel)
        == snap_summary["snapshot_verification_preserved"]["source"] and None
        if False else (
            ver.get("all_pass") is True and ver.get("n_checks") == 21
            and ver.get("n_failed") == 0
            and len(ver.get("checks", [])) == 21
            and all(c.get("ok") is True for c in ver["checks"])
            and sha(REPO / ver_rel) == sha_at(SNAPSHOT, ver_rel)),
        {"source": ver_rel, "all_pass": ver.get("all_pass"),
         "n_checks": ver.get("n_checks"), "n_failed": ver.get("n_failed"),
         "sha256": sha(REPO / ver_rel),
         "matches_snapshot_summary_claim": (
             ver.get("all_pass") == snap_summary["snapshot_verification_preserved"]["all_pass"]
             and ver.get("n_checks") == snap_summary["snapshot_verification_preserved"]["n_checks"]
             and ver.get("n_failed") == snap_summary["snapshot_verification_preserved"]["n_failed"])})
    chk("preserved_final_checks_21_green",
        fin.get("all_pass") is True and fin.get("n_checks") == 21
        and fin.get("n_failed") == 0 and fin.get("failed_checks") == []
        and sha(REPO / fin_rel) == sha_at(SNAPSHOT, fin_rel),
        {"source": fin_rel, "all_pass": fin.get("all_pass"),
         "n_checks": fin.get("n_checks"), "n_failed": fin.get("n_failed"),
         "sha256": sha(REPO / fin_rel),
         "matches_snapshot_summary_claim": (
             fin.get("all_pass") == snap_summary["snapshot_final_checks_preserved"]["all_pass"]
             and fin.get("n_checks") == snap_summary["snapshot_final_checks_preserved"]["n_checks"]
             and fin.get("n_failed") == snap_summary["snapshot_final_checks_preserved"]["n_failed"])})
    v_by_id = {c["id"]: c.get("ok") for c in ver.get("checks", [])}
    chk("preserved_verification_posture_closed",
        v_by_id.get("no_audit_gate_authored") is True
        and v_by_id.get("no_serve_verdict_issued") is True
        and fin.get("serve_verdict_issued") is False
        and fin.get("owner_decision_required") is False
        and fin.get("continue_recommended") is False
        and fin.get("gate") is None
        and fin.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT",
        {"verification_no_serve_verdict_issued_check": v_by_id.get("no_serve_verdict_issued"),
         "verification_no_audit_gate_authored_check": v_by_id.get("no_audit_gate_authored"),
         "final_serve_verdict_issued": fin.get("serve_verdict_issued"),
         "final_owner_decision_required": fin.get("owner_decision_required"),
         "final_continue_recommended": fin.get("continue_recommended"),
         "final_gate": fin.get("gate")})

    diag_rel = "results/evaluation/operational_resume_50437017118/diagnosis.json"
    report_rel = "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md"
    runrec_rel = "results/evaluation/orchestration/50437017118_run_record.json"
    diag = json.loads(node_at(SNAPSHOT, diag_rel))
    report_txt = (node_at(SNAPSHOT, report_rel) or b"").decode("utf-8")
    chk("snapshot_artifacts_byte_identical_to_snapshot",
        all(sha_at(SNAPSHOT, r) == sha(REPO / r) for r in
            (snap_summary_rel, diag_rel, report_rel, runrec_rel,
             "results/evaluation/orchestration/50437017118_diagnosis.json")),
        {r: {"snapshot": sha_at(SNAPSHOT, r),
             "current": sha(REPO / r) if (REPO / r).is_file() else None}
         for r in (snap_summary_rel, diag_rel, report_rel, runrec_rel,
                   "results/evaluation/orchestration/50437017118_diagnosis.json")})
    chk("snapshot_diagnosis_claims",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("producer_defect_found") is False
        and diag.get("snapshot_preserved") is True
        and diag.get("no_gate_authored_by_this_resume") is True
        and diag.get("no_frozen_bar_touched") is True
        and diag.get("has_team_branch_on_origin") is True
        and diag.get("has_audit_branch_on_origin") is False
        and diag.get("snapshot_head") == SNAPSHOT_PARENT
        and diag.get("snapshot_matches_origin_team_branch") is True
        and diag.get("diagnosed_run_id") == "50437017118",
        {k: diag.get(k) for k in ("verdict", "producer_defect_found",
                                  "snapshot_preserved", "snapshot_head",
                                  "has_audit_branch_on_origin",
                                  "no_gate_authored_by_this_resume")})
    chk("snapshot_report_carries_key_claims",
        all(tok in report_txt for tok in (
            "50437017118", "step 5 `Independent audit`",
            "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
            "NOT_YET_DISCRIMINATING", "P1=True, P2=False, P3=False",
            "PENDING_INDEPENDENT_AUDIT", "no serve verdict was issued",
            "no_serve_verdict_issued", "continue_recommended=false",
            "40258497460")),
        {"report_sha256": sha(REPO / report_rel),
         "tokens_checked": 10})
    chk("snapshot_summary_claims",
        snap_summary.get("diagnosis_verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and snap_summary.get("team_success") is True
        and snap_summary.get("audit_step5_failure") is True
        and snap_summary.get("no_frozen_bar_touched") is True
        and snap_summary.get("no_serve_verdict_issued") is True
        and snap_summary.get("continue_recommended") is False
        and snap_summary.get("owner_decision_required") is False
        and snap_summary.get("v68_item2_verdict") == "NOT_YET_DISCRIMINATING"
        and snap_summary.get("v68_item2_preconditions", {}).get(
            "P1_rejection_incumbent_leg_landed") is True
        and snap_summary.get("v68_item2_preconditions", {}).get(
            "P2_full_flagship_family_regenerated") is False
        and snap_summary.get("v68_item2_preconditions", {}).get(
            "P3_packet_of_record_non_vacuous") is False,
        {k: snap_summary.get(k) for k in
         ("diagnosis_verdict", "team_success", "audit_step5_failure",
          "no_serve_verdict_issued", "continue_recommended", "v68_item2_verdict")})
    hist_rel = "results/evaluation/operational_resume_50433486525/resume_50437017118_summary.json"
    hist = json.loads(node_at(SNAPSHOT, hist_rel))
    chk("historical_inconsistency_preserved_byte_exact",
        hist.get("no_serve_verdict_issued") is False
        and sha_at(SNAPSHOT, hist_rel) == sha(REPO / hist_rel)
        and diag["observed_inconsistency_in_snapshot"]["file"] == hist_rel
        and diag["observed_inconsistency_in_snapshot"]["field"] == "no_serve_verdict_issued"
        and diag["observed_inconsistency_in_snapshot"]["value"] is False
        and snap_summary["observed_inconsistency_recorded"]["value"] is False,
        {"historical_file": hist_rel,
         "historical_value": hist.get("no_serve_verdict_issued"),
         "sha256": sha_at(SNAPSHOT, hist_rel),
         "disposition": diag["observed_inconsistency_in_snapshot"]["disposition"]})
    added_evidence = [
        "results/evaluation/orchestration/50437017118_run_record.json",
        "results/evaluation/orchestration/50437017118_diagnosis.json",
        "results/evaluation/operational_resume_50437017118/diagnosis.json",
        "results/evaluation/operational_resume_50437017118/summary.json",
        "reports/evaluation/OPERATIONAL_RESUME_50437017118_AUDIT_READY.md",
    ]
    chk("snapshot_added_evidence_unchanged",
        all(sha_at(SNAPSHOT, r) == sha(REPO / r) for r in added_evidence),
        {r: sha_at(SNAPSHOT, r) for r in added_evidence})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-preserved-snapshot-verification/1",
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
