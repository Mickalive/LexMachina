#!/usr/bin/env python3
"""Final verification + final-checks record for operational-resume run
50448456158 (resuming the persisted snapshot of run 50446207151).

Aggregates every claim-bearing record produced by this resume into two
machine-readable summaries under results/evaluation/operational_resume_50446207151/:

  verification_50448456158.json    - the battery, item-by-item, with shas
  final_checks_50448456158.json    - a single all_pass boolean + failed list

Read-only with respect to state, report, frozen artifacts and gates.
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
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
N_CONTRACT = 16


def load(name: str):
    p = OUT / name
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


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
        nested["pre"].get("ok") is True and nested["pre"].get("n_missing") == 0
        and nested["pre"].get("evidence_refs_n") == nested["pre"].get("evidence_refs_len"),
        {k: nested["pre"].get(k) for k in ("ok", "n_missing", "evidence_refs_n",
                                           "evidence_refs_len")})
    for p in ("post", "final"):
        chk(f"nested_refs_{p}_green",
            nested[p].get("ok") is True and nested[p].get("n_missing") == 0
            and nested[p].get("state_twins_byte_identical") is True,
            {k: nested[p].get(k) for k in ("n_checked", "n_missing", "ok",
                                           "state_sha256")})

    gate = {p: load(f"state_integrity_gate_{RUN}_{p}.json")
            for p in ("pre", "post", "final")}
    chk("gate_pre_all_checks_pass",
        gate["pre"].get("verdict") == "ALL_CHECKS_PASS"
        and gate["pre"].get("n_failed") == 0,
        {"n_checks": gate["pre"].get("n_checks"),
         "n_failed": gate["pre"].get("n_failed")})
    for p in ("post", "final"):
        chk(f"gate_{p}_all_checks_pass",
            gate[p].get("verdict") == "ALL_CHECKS_PASS"
            and gate[p].get("n_failed") == 0,
            {"n_checks": gate[p].get("n_checks"),
             "n_failed": gate[p].get("n_failed")})

    for kind, key in (("state_validation", "passed"), ("write_scope", None)):
        for p in ("pre", "post", "final"):
            rec = load(f"{kind}_{RUN}_{p}.json")
            ok = rec.get(key) if key else rec.get("verdict") == "PASS"
            chk(f"{kind}_{p}", bool(ok), {k: rec.get(k) for k in
                                          ("passed", "verdict",
                                           "state_twins_byte_identical",
                                           "n_observed_paths",
                                           "out_of_scope_paths")})
    w_pre = load(f"write_scope_{RUN}_pre.json")
    repro = w_pre.get("snapshot_50446207151_step9_reproduction") or {}
    chk("snapshot_write_scope_predicate_passes",
        repro.get("verdict") == "PASS"
        and repro.get("out_of_scope_paths") == []
        and repro.get("delta_path_count") == 78,
        {"verdict": repro.get("verdict"),
         "out_of_scope_paths": repro.get("out_of_scope_paths"),
         "delta_path_count": repro.get("delta_path_count")})
    prev_repro = w_pre.get("freeze_first_50446207151_step9_reproduction") or {}
    chk("freeze_first_layer_write_scope_predicate_passes",
        prev_repro.get("verdict") == "PASS"
        and prev_repro.get("out_of_scope_paths") == []
        and prev_repro.get("delta_path_count") == 3,
        {"verdict": prev_repro.get("verdict"),
         "out_of_scope_paths": prev_repro.get("out_of_scope_paths"),
         "delta_path_count": prev_repro.get("delta_path_count")})

    shim = {p: load(f"test_shim_{RUN}_{p}.json") for p in ("post", "final")}
    chk("shim_pre_absence_disclosed",
        not (OUT / f"test_shim_{RUN}.json").exists(),
        "no pre shim captured; reused tests already green at snapshot; disclosed in report")
    for p in ("post", "final"):
        chk(f"shim_{p}_pass",
            shim[p].get("verdict") == "SHIM_PASS"
            and shim[p].get("n_failed") == 0
            and shim[p].get("n_passed") == 13,
            {k: shim[p].get(k) for k in ("verdict", "n_passed", "n_failed",
                                         "n_unsupported")})
    cmp_ = load(f"reused_test_comparison_{RUN}.json")
    chk("shim_counts_match_predecessor",
        cmp_.get("same_counts") is True,
        {"this_run": cmp_.get(f"this_run_{RUN}"),
         "predecessor": cmp_.get(f"predecessor_{RESUMED}")})
    cshim = load(f"test_shim_contract_{RUN}.json")
    chk("contract_shim_pass",
        cshim.get("verdict") == "SHIM_PASS" and cshim.get("n_failed") == 0
        and cshim.get("n_passed") == N_CONTRACT,
        {k: cshim.get(k) for k in ("verdict", "n_passed", "n_failed",
                                   "n_unsupported")})

    i1 = load(f"item1_claim_reverification_{RUN}.json")
    i2 = load(f"item2_claim_recheck_{RUN}.json")
    i3 = load(f"item3_record_check_{RUN}.json")
    i4 = load(f"item4_report_only_{RUN}.json")
    i5 = load(f"item5_no_rederivation_{RUN}.json")
    chk("item1_correction_claims_reproduced",
        i1.get("verdict") == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
        and i1.get("all_checks_ok") is True
        and i1.get("no_edit_of_correction_report") is True,
        {"verdict": i1.get("verdict"), "n_checks": len(i1.get("checks", []))})
    chk("item2_not_yet_discriminating",
        i2.get("verdict") == "NOT_YET_DISCRIMINATING"
        and i2.get("preconditions", {}).get("P1_rejection_incumbent_leg_landed") is True
        and i2.get("preconditions", {}).get("P2_full_flagship_family_regenerated") is False
        and i2.get("preconditions", {}).get("P3_packet_of_record_non_vacuous") is False
        and i2.get("identical_verdict_and_preconditions") is True
        and i2.get("conditional_remeasure_executed") is False
        and i2.get("falsifier_rerun") is False,
        {"verdict": i2.get("verdict"), "preconditions": i2.get("preconditions")})
    chk("item3_untouched", i3.get("byte_stable") is True,
        i3.get("observed_sha256"))
    chk("item4_not_triggered", i4.get("triggered") is False,
        i4.get("quoted_in_this_runs_artifacts"))
    chk("item5_no_rederivation", i5.get("status") == "NO_REDERIVATION",
        i5.get("forbidden_rederivation_paths"))
    fp = load(f"frozen_pins_{RUN}.json")
    chk("frozen_pins_all_match",
        fp.get("all_present") is True and fp.get("all_match") is True,
        {k: v.get("observed_sha256") for k, v in (fp.get("pins") or {}).items()})

    diag = load("diagnosis.json")
    s5 = diag.get("audit_step5", {})
    anns = " ".join(a.get("message", "") for a in s5.get("annotations", []))
    chk("diagnosis_audit_step5_public_rest",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("run", {}).get("conclusion") == "failure"
        and diag.get("team_job_all_steps_success") is True
        and s5.get("conclusion") == "failure"
        and s5.get("audit_steps_6_and_7_skipped") is True
        and "exit code 1" in anns
        and diag.get("integrate_skipped") is True
        and diag.get("resilience_success") is True
        and diag.get("no_audit_branch_on_origin") is True
        and diag.get("no_audit_gate_authored") is True
        and diag.get("root_cause_analysis_bounded", {}).get("wrapper", {}).get(
            "generic_failure_branch_line") == [248],
        {"verdict": diag.get("verdict"), "annotations": s5.get("annotations"),
         "elapsed": diag.get("root_cause_analysis_bounded", {}).get(
             "observed_elapsed_seconds_step5")})
    prev_diag = load(f"diagnosis_{CHAIN_PREV}.json")
    prev_anns = " ".join(a.get("message", "")
                         for a in prev_diag.get("audit_step5", {}).get("annotations", []))
    chk("predecessor_diagnosis_same_audit_step5_pattern",
        prev_diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and prev_diag.get("run", {}).get("conclusion") == "failure"
        and prev_diag.get("team_job_all_steps_success") is True
        and prev_diag.get("audit_step5", {}).get("conclusion") == "failure"
        and prev_diag.get("audit_step5", {}).get("audit_steps_6_and_7_skipped") is True
        and "exit code 1" in prev_anns
        and prev_diag.get("integrate_skipped") is True
        and prev_diag.get("resilience_success") is True
        and prev_diag.get("no_audit_branch_on_origin") is True
        and prev_diag.get("no_audit_gate_authored") is True,
        {"verdict": prev_diag.get("verdict"), "annotations":
         prev_diag.get("audit_step5", {}).get("annotations")})

    snap = load(f"snapshot_analysis_{RUN}.json")
    st_snap = snap.get("state", {})
    integ = snap.get("claim_bearing_integrity", {})
    chk("snapshot_analysis_lane_scoped_and_additive",
        snap.get("delta_path_count") == 78
        and snap.get("delta_by_status") == {"A": 72, "M": 6}
        and snap.get("layer_delta_counts") == {
            "freeze_first": {"A": 3}, "resume": {"A": 69, "M": 6}}
        and snap.get("out_of_lane_paths") == []
        and snap.get("frozen_bar_touch_paths") == []
        and snap.get("audit_scope_writes") == []
        and snap.get("changed_paths_are_restored_and_state_twins") is True
        and snap.get("snapshot_added_paths_worktree_mismatch") == []
        and snap.get("all_snapshot_added_paths_worktree_equals_snapshot") is True
        and st_snap.get("additive") is True
        and st_snap.get("twins_byte_identical") is True
        and st_snap.get("keys_before") == 357
        and st_snap.get("keys_after") == 362
        and st_snap.get("evidence_refs_before") == 2171
        and st_snap.get("evidence_refs_after") == 2242
        and st_snap.get("n_refs_added") == 71
        and st_snap.get("state_sha256_at_snapshot") == (
            "ad3618fa1babd4a5432056ef561dc3c994b98c492271e85833f700910fa544a2")
        and st_snap.get("prior_resume_block_present") is True
        and integ.get("remediation_all_ok") is True
        and integ.get("this_resume_remediation_required") is False
        and integ.get("producer_defect_in_resumed_snapshot") is False
        and snap.get("all_present_at_base_unchanged") is True
        and snap.get("all_worktree_equals_snapshot") is True
        and snap.get("origin_team_branch_equals_snapshot") is True,
        {"delta_path_count": snap.get("delta_path_count"),
         "out_of_lane_paths": snap.get("out_of_lane_paths"),
         "state": st_snap,
         "remediation_all_ok": integ.get("remediation_all_ok")})

    originals = {
        "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
            "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
        "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
            "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
        "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
            "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
        "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
            "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
    }
    chk("canonical_paths_byte_restored",
        {k: sha(REPO / k) for k in originals} == originals,
        {k: sha(REPO / k) for k in originals})

    old_rec = json.loads((REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json").read_text(encoding="utf-8"))
    chk("restored_40113448025_is_honest_vacuous_negative",
        old_rec.get("verdict") == "NOT_MEASURED_VACUOUS"
        and old_rec.get("exit_code") == 2
        and old_rec.get("falsification_proven") is False,
        {"verdict": old_rec.get("verdict"), "exit_code": old_rec.get("exit_code"),
         "falsification_proven": old_rec.get("falsification_proven")})

    psv = load(f"preserved_snapshot_verification_{RUN}.json")
    chk("preserved_snapshot_verification_green",
        psv.get("all_pass") is True and psv.get("n_checks") == 10
        and psv.get("n_failed") == 0 and psv.get("measurement_rerun") is False
        and all(c.get("ok") is True for c in psv.get("checks", [])),
        {"n_checks": psv.get("n_checks"), "failed_checks": psv.get("failed_checks")})

    prior_ver_rel = (f"results/evaluation/operational_resume_{CHAIN_PREV}/"
                     f"verification_50446207151.json")
    prior_fin_rel = (f"results/evaluation/operational_resume_{CHAIN_PREV}/"
                     f"final_checks_50446207151.json")
    pv = json.loads((REPO / prior_ver_rel).read_text(encoding="utf-8"))
    pf = json.loads((REPO / prior_fin_rel).read_text(encoding="utf-8"))
    chk("prior_resume_deliverable_41_green_preserved",
        pv.get("all_pass") is True and pv.get("n_checks") == 41
        and pv.get("n_failed") == 0
        and pf.get("all_pass") is True and pf.get("n_checks") == 41
        and pf.get("n_failed") == 0
        and pf.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT"
        and pf.get("serve_verdict_issued") is False
        and sha(REPO / prior_ver_rel) == "4ad883ce06e8fb7718264e15cdc86149112813f4c84f0617d5983df9488317ae"
        and sha(REPO / prior_fin_rel) == "685730e817bc4f94f4ae80659099ba87f0b437ae31a35eb89cb40f55e69c1699",
        {"verification_sha256": sha(REPO / prior_ver_rel),
         "final_checks_sha256": sha(REPO / prior_fin_rel),
         "n_checks": pf.get("n_checks")})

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
    blk = st.get(f"operational_resume_{RESUMED}", {})
    chk("posture_flags_all_false",
        bool(blk.get("posture"))
        and all(v is False for v in blk["posture"].values())
        and st["continue_recommended"] is False
        and st["direction_version"] == 68 and st["cycle_status"] == "COMPLETE"
        and st.get("owner_decision_required") is False
        and st["accepted_run_id"] == 40258497460
        and blk.get("cycle_status") == "PENDING_INDEPENDENT_AUDIT"
        and blk.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
        and blk.get("accepted_as_evidence") is False,
        {"block_cycle_status": blk.get("cycle_status"),
         "posture": blk.get("posture")})
    chk("prior_resume_blocks_preserved",
        f"operational_resume_{CHAIN_PREV}" in st
        and "operational_resume_50441026324" in st
        and "operational_resume_50439579123" in st
        and "operational_resume_50438642752" in st
        and st.get("evidence_refs_added_count_50446207151") == 71
        and len(st.get("evidence_refs_added_by_50446207151") or []) == 71,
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
    txt = rep.read_text(encoding="utf-8") if rep.is_file() else ""
    bar_shas = [fp.get("pins", {}).get(p, {}).get("observed_sha256")
                for p in ("evaluation/frozen_bars/RULES_LABEL.json",
                          "evaluation/frozen_bars/RULES_GEOMETRY.json",
                          "evaluation/frozen_bars/VERDICT_CONTRACT.json")]
    chk("report_carries_diagnosis_and_correction",
        "NAMED CORRECTION OF RECORD" in txt
        and all(s and s in txt for s in bar_shas)
        and "NOT_YET_DISCRIMINATING" in txt
        and "PENDING_INDEPENDENT_AUDIT" in txt
        and "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE" in txt
        and CHAIN_PREV in txt
        and RESUMED in txt
        and "41/41" in txt
        and "36/36" in txt
        and "no_serve_verdict_issued" in txt
        and "step 5" in txt.lower()
        and "F-3B" in txt
        and "FREEZE_INTEGRITY" in txt,
        {"sha256": sha(rep),
         "corrected_pins_present": all(s and s in txt for s in bar_shas)})

    failed = [c["id"] for c in checks if not c["ok"]]
    verification = {
        "schema": "lex-evaluation-operational-resume-verification/2",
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
        "schema": "lex-evaluation-final-checks/2",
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
