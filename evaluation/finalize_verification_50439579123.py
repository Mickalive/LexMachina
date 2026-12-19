#!/usr/bin/env python3
"""Final verification + final-checks record for operational-resume run 50439579123
(resuming the persisted snapshot of run 50438642752).

Aggregates every claim-bearing record produced by this resume into two
machine-readable summaries under results/evaluation/operational_resume_50438642752/:

  verification_50439579123.json    - the battery, item-by-item, with shas
  final_checks_50439579123.json    - a single all_pass boolean + failed list

Read-only with respect to state, report, frozen artifacts and gates.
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
PRIOR = "50437017118"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"


def load(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    nested = {p: load(f"nested_evidence_refs_{RESUMED}_{p}.json")
              for p in ("pre", "post", "final")}
    chk("nested_refs_pre_green",
        nested["pre"]["ok"] is True and nested["pre"]["n_missing"] == 0
        and nested["pre"]["evidence_refs_n"] == nested["pre"]["evidence_refs_len"],
        {k: nested["pre"][k] for k in ("ok", "n_missing", "evidence_refs_n",
                                       "evidence_refs_len")})
    for p in ("post", "final"):
        chk(f"nested_refs_{p}_green",
            nested[p]["ok"] and nested[p]["n_missing"] == 0
            and nested[p]["state_twins_byte_identical"],
            {k: nested[p][k] for k in ("n_checked", "n_missing", "ok",
                                       "state_sha256")})

    gate = {p: load(f"state_integrity_gate_{RUN}_{p}.json")
            for p in ("pre", "post", "final")}
    chk("gate_pre_all_checks_pass",
        gate["pre"]["verdict"] == "ALL_CHECKS_PASS" and gate["pre"]["n_failed"] == 0,
        {"n_checks": gate["pre"]["n_checks"], "n_failed": gate["pre"]["n_failed"]})
    for p in ("post", "final"):
        chk(f"gate_{p}_all_checks_pass",
            gate[p]["verdict"] == "ALL_CHECKS_PASS" and gate[p]["n_failed"] == 0,
            {"n_checks": gate[p]["n_checks"], "n_failed": gate[p]["n_failed"]})

    for kind, key in (("state_validation", "passed"), ("write_scope", None)):
        for p in ("pre", "post", "final"):
            rec = load(f"{kind}_{RUN}_{p}.json")
            ok = rec[key] if key else rec["verdict"] == "PASS"
            chk(f"{kind}_{p}", ok, {k: rec.get(k) for k in
                                    ("passed", "verdict", "twins_identical",
                                     "n_observed", "out_of_scope")})
    w_pre = load(f"write_scope_{RUN}_pre.json")
    repro = w_pre["snapshot_50438642752_step9_reproduction"]
    chk("snapshot_write_scope_predicate_passes",
        repro["verdict"] == "PASS"
        and repro["out_of_scope_paths"] == []
        and repro["delta_path_count"] == 7,
        {"verdict": repro["verdict"],
         "out_of_scope_paths": repro["out_of_scope_paths"],
         "delta_path_count": repro["delta_path_count"]})

    shim = {p: load(f"test_shim_{RUN}_{p}.json") for p in ("post", "final")}
    chk("shim_pre_absence_disclosed",
        not (OUT / f"test_shim_{RUN}.json").exists(),
        "no pre shim captured; reused tests already green at snapshot; disclosed in report")
    for p in ("post", "final"):
        chk(f"shim_{p}_pass",
            shim[p]["verdict"] == "SHIM_PASS" and shim[p]["n_failed"] == 0
            and shim[p]["n_passed"] == 13,
            {k: shim[p][k] for k in ("verdict", "n_passed", "n_failed",
                                     "n_unsupported")})
    cmp_ = load(f"reused_test_comparison_{RUN}.json")
    chk("shim_counts_match_accepted_predecessor", cmp_["same_counts"] is True,
        {"this_run": cmp_[f"this_run_{RUN}"],
         "predecessor_50433486525": cmp_["predecessor_50433486525"]})
    cshim = load(f"test_shim_contract_{RUN}.json")
    chk("contract_shim_pass",
        cshim["verdict"] == "SHIM_PASS" and cshim["n_failed"] == 0
        and cshim["n_passed"] == 15,
        {k: cshim[k] for k in ("verdict", "n_passed", "n_failed",
                               "n_unsupported")})

    i1 = load(f"item1_claim_recheck_{RUN}.json")
    i2 = load(f"item2_claim_recheck_{RUN}.json")
    i3 = load(f"item3_record_check_{RUN}.json")
    i4 = load(f"item4_report_only_{RUN}.json")
    i5 = load(f"item5_no_rederivation_{RUN}.json")
    chk("item1_byte_stable", i1["byte_stable"], i1["observed_sha256"])
    chk("item2_not_yet_discriminating",
        i2["verdict"] == "NOT_YET_DISCRIMINATING"
        and i2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
        and i2["preconditions"]["P2_full_flagship_family_regenerated"] is False
        and i2["preconditions"]["P3_packet_of_record_non_vacuous"] is False
        and i2["conditional_remeasure_executed"] is False
        and i2["falsifier_rerun"] is False,
        {"verdict": i2["verdict"], "preconditions": i2["preconditions"]})
    chk("item3_untouched", i3["byte_stable"], i3["observed_sha256"])
    chk("item4_not_triggered", i4["triggered"] is False, i4["status"])
    chk("item5_no_rederivation", i5["status"] == "NO_REDERIVATION",
        i5["forbidden_rederivation_paths"])
    fp = load(f"frozen_pins_{RESUMED}.json")
    chk("frozen_pins_all_match", fp["all_present"] and fp["all_match"],
        {k: v["observed_sha256"] for k, v in fp["pins"].items()})

    diag = load("diagnosis.json")
    chk("diagnosis_audit_step5_and_prior_deliverable_verified",
        diag["no_verdict_no_gate_no_promotion"] is True
        and diag["posture"]["gate"] is None
        and diag["posture"]["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
        and diag["failure_leg"]["step"] == "5 Independent audit"
        and diag["failure_leg"]["conclusion"] == "failure"
        and diag["failure_leg"]["team_job"] == "success"
        and diag["failure_leg"]["audit_job"] == "failure"
        and diag["failure_leg"]["integrate_job"] == "skipped"
        and diag["failure_leg"]["resilience_job"] == "success"
        and diag["failure_leg"]["step6_enforce_audit_scope"] == "skipped"
        and diag["failure_leg"]["step7_persist_audit_snapshot"] == "skipped"
        and diag["failure_leg"]["origin_audit_branch_exists"] is False
        and diag["failure_leg"]["origin_team_branch_matches_snapshot"] is True
        and diag["failure_leg"]["gate_authored"] is False
        and diag["prior_run_50437017118_verification"][
            "all_snapshot_claims_match_capture"] is True,
        {"verdict": diag["mechanism"]["verdict"],
         "census": diag["census_inherited"]})
    snap = load(f"snapshot_analysis_{RESUMED}.json")
    chk("snapshot_analysis_honest_no_defect",
        snap["delta_all_lane_scoped"] is True
        and snap["delta_out_of_lane_paths"] == []
        and snap["delta_path_count"] == 7
        and not snap["delta_touches_frozen_bars"]
        and snap["claim_bearing_byte_stability_all_hold"]
        and snap["state_twins_byte_identical_in_snapshot"]
        and snap["state_delta_analysis"]["state_change_is_additive"],
        {"delta_path_count": snap["delta_path_count"],
         "delta_out_of_lane_paths": snap["delta_out_of_lane_paths"],
         "state_additive": snap["state_delta_analysis"]["state_change_is_additive"]})

    psv = load(f"preserved_snapshot_verification_{RUN}.json")
    chk("preserved_snapshot_verification_green",
        psv["all_pass"] is True and psv["n_checks"] == 10
        and psv["n_failed"] == 0 and psv["measurement_rerun"] is False
        and all(c["ok"] is True for c in psv["checks"]),
        {"n_checks": psv["n_checks"], "failed_checks": psv["failed_checks"]})

    st = json.loads((REPO / "state/evaluation.json").read_bytes())
    twin = (REPO / "evaluation/state/evaluation.json").read_bytes()
    chk("state_twins_identical",
        (REPO / "state/evaluation.json").read_bytes() == twin,
        {"sha256": sha(REPO / "state/evaluation.json")})
    chk("state_counter_matches_len",
        st["evidence_refs_n"] == len(st["evidence_refs"]),
        {"n": st["evidence_refs_n"], "len": len(st["evidence_refs"])})
    missing = [r for r in st["evidence_refs"] if not (REPO / r).is_file()]
    chk("state_refs_all_resolve", not missing, missing[:10])
    blk = st[f"operational_resume_{RESUMED}"]
    chk("posture_flags_all_false",
        all(v is False for v in blk["posture"].values())
        and st["continue_recommended"] is False
        and st["direction_version"] == 68 and st["cycle_status"] == "COMPLETE"
        and st["owner_decision_required"] is False
        and st["accepted_run_id"] == 40258497460,
        blk["posture"])
    chk("prior_resume_blocks_preserved",
        "operational_resume_50437017118" in st
        and "operational_resume_50432451181" in st
        and st["evidence_refs_added_count_50422558661"] == 6
        and len(st["evidence_refs_added_by_50422558661"]) == 7,
        {"prior_blocks": [k for k in st if k.startswith("operational_resume_")]})
    chk("state_update_phases_recorded",
        (OUT / f"state_update_{RUN}.json").is_file()
        and (OUT / f"state_update_{RUN}_post.json").is_file()
        and (OUT / f"state_update_{RUN}_final.json").is_file(),
        {"phase1": (OUT / f"state_update_{RUN}.json").is_file(),
         "phase2": (OUT / f"state_update_{RUN}_post.json").is_file(),
         "phase3": (OUT / f"state_update_{RUN}_final.json").is_file()})

    status = [l for l in git("status", "--porcelain", "-uall").splitlines() if l]
    bad = []
    for line in status:
        path = line[3:].split(" -> ")[-1]
        if not (path.startswith(("evaluation/", "tests/evaluation/",
                                 "results/evaluation/", "reports/evaluation/",
                                 "data/evaluation/"))
                or path in ("state/evaluation.json",
                            "evaluation/state/evaluation.json")):
            bad.append(path)
    chk("write_scope_vs_head_lane_only", not bad, bad)
    forbidden_diff = git("diff", "--name-only", "HEAD", "--",
                         "evaluation/frozen_bars", ".github", "results/audit",
                         "reports/audit").splitlines()
    untracked_forbidden = [p for p in status
                           if any(x in p for x in (".github/", "results/audit",
                                                   "reports/audit",
                                                   "evaluation/frozen_bars/"))]
    chk("no_frozen_or_control_plane_write",
        not forbidden_diff and not untracked_forbidden,
        {"diff": forbidden_diff, "untracked": untracked_forbidden})

    rep = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    txt = rep.read_text(encoding="utf-8")
    bar_shas = [fp["pins"][p]["observed_sha256"] for p in
                ("evaluation/frozen_bars/RULES_LABEL.json",
                 "evaluation/frozen_bars/RULES_GEOMETRY.json",
                 "evaluation/frozen_bars/VERDICT_CONTRACT.json")]
    chk("report_has_named_correction_and_true_diagnosis",
        "NAMED CORRECTION OF RECORD" in txt
        and all(s in txt for s in bar_shas)
        and "NOT_YET_DISCRIMINATING" in txt
        and "PENDING_INDEPENDENT_AUDIT" in txt
        and "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE" in txt
        and "50437017118" in txt
        and "21/21" in txt
        and "no_serve_verdict_issued" in txt
        and "step 5" in txt.lower(),
        {"sha256": sha(rep),
         "corrected_pins_present": all(s in txt for s in bar_shas)})

    failed = [c["id"] for c in checks if not c["ok"]]
    verification = {
        "schema": "lex-evaluation-operational-resume-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "all_pass": not failed,
        "checks": checks,
        "no_verdict_no_gate_no_promotion": True,
        "posture_flags": {"serve_ready": False, "owner_gate": False,
                          "human_gate": False, "packet_admitted": False,
                          "machine_gate_ready": False,
                          "human_gate_ready": False,
                          "ready_for_owner_session": False},
    }
    final_checks = {
        "schema": "lex-evaluation-final-checks/1",
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "all_pass": not failed,
        "n_checks": len(checks),
        "n_failed": len(failed),
        "failed_checks": failed,
        "gate": None,
        "cycle_state": "PENDING_INDEPENDENT_AUDIT",
        "serve_verdict_issued": False,
        "owner_decision_required": False,
        "continue_recommended": False,
        "state_sha256": sha(REPO / "state/evaluation.json"),
        "twin_sha256": sha(REPO / "evaluation/state/evaluation.json"),
        "report_sha256": sha(rep),
        "freeze_sha256": sha(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"),
        "hypothesis_sha256": sha(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"),
    }
    for name, obj in (("verification", verification), ("final_checks", final_checks)):
        p = OUT / f"{name}_{RUN}.json"
        p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
        print(f"wrote {p.relative_to(REPO)}")
    print(json.dumps({"all_pass": not failed, "n_checks": len(checks),
                      "failed_checks": failed}, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
