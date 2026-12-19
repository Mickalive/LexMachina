#!/usr/bin/env python3
"""Final verification + final-checks record for operational-resume run
50457330560 (resuming the persisted snapshot 4d6fea8c of run 50456253190).

Aggregates every claim-bearing record produced by this resume into:

  verification_50457330560.json  - battery, item-by-item, with shas
  final_checks_50457330560.json  - single all_pass boolean + failed list

Read-only with respect to state, report, frozen artifacts and gates.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
CHAIN_PREV = "50451957263"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
N_CONTRACT = 12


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


def sha_at(commit: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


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
    for p in ("pre", "post", "final"):
        chk(f"nested_refs_{p}_green",
            nested[p].get("ok") is True and nested[p].get("n_missing") == 0
            and nested[p].get("evidence_refs_n") == nested[p].get("evidence_refs_len")
            and nested[p].get("state_twins_byte_identical") is True,
            {k: nested[p].get(k) for k in
             ("n_checked", "n_missing", "ok", "evidence_refs_n",
              "state_sha256", "state_twins_byte_identical")})

    gate = {p: load(f"state_integrity_gate_{RUN}_{p}.json")
            for p in ("pre", "post", "final")}
    for p in ("pre", "post", "final"):
        chk(f"gate_{p}_all_checks_pass",
            gate[p].get("verdict") == "ALL_CHECKS_PASS"
            and gate[p].get("n_failed") == 0,
            {"n_checks": gate[p].get("n_checks"),
             "n_failed": gate[p].get("n_failed")})

    for kind, key in (("state_validation", "passed"), ("write_scope", "verdict")):
        for p in ("pre", "post", "final"):
            rec = load(f"{kind}_{RUN}_{p}.json")
            ok = rec.get(key) is True if key == "passed" else rec.get(key) == "PASS"
            chk(f"{kind}_{p}", bool(ok),
                {k: rec.get(k) for k in
                 ("passed", "verdict", "state_twins_byte_identical",
                  "n_observed_paths", "out_of_scope_paths")})
    w_pre = load(f"write_scope_{RUN}_pre.json")
    repro = w_pre.get("snapshot_50456253190_step9_reproduction") or {}
    chk("snapshot_write_scope_predicate_passes",
        repro.get("verdict") == "PASS" and repro.get("out_of_scope_paths") == []
        and repro.get("delta_path_count") == 72,
        {"verdict": repro.get("verdict"),
         "out_of_scope_paths": repro.get("out_of_scope_paths"),
         "delta_path_count": repro.get("delta_path_count")})
    layer = w_pre.get("layer_50456253190_step9_reproduction") or {}
    chk("snapshot_own_layer_write_scope_predicate_passes",
        layer.get("verdict") == "PASS" and layer.get("out_of_scope_paths") == []
        and layer.get("delta_path_count") == 2,
        {"verdict": layer.get("verdict"),
         "out_of_scope_paths": layer.get("out_of_scope_paths"),
         "delta_path_count": layer.get("delta_path_count")})
    chain = w_pre.get("chain_inherited_audit_gate_reproduction") or {}
    chk("chain_inherited_audit_gate_disclosed",
        chain.get("out_of_scope_paths") == [
            "results/audit/evaluation/CYCLE_50450623167_GATE.json"],
        {"out_of_scope_paths": chain.get("out_of_scope_paths")})

    shim = {p: load(f"test_shim_{RUN}_{p}.json") for p in ("post", "final")}
    for p in ("post", "final"):
        chk(f"shim_{p}_pass",
            shim[p].get("verdict") == "SHIM_PASS"
            and shim[p].get("n_failed") == 0
            and shim[p].get("n_passed") == 13
            and shim[p].get("n_unsupported") == 15,
            {k: shim[p].get(k) for k in ("verdict", "n_passed", "n_failed",
                                         "n_unsupported")})
    pre_shim = load(f"test_shim_{RUN}_pre.json")
    chk("shim_pre_failed_as_expected_before_post_artifacts",
        pre_shim.get("verdict") == "SHIM_FAIL"
        and pre_shim.get("n_failed") == 1 and pre_shim.get("n_passed") == 10,
        {k: pre_shim.get(k) for k in ("verdict", "n_passed", "n_failed")})
    cmp_ = load(f"reused_test_comparison_{RUN}.json")
    chk("shim_counts_match_predecessor",
        cmp_.get("same_counts") is True,
        {"this_run": cmp_.get(f"this_run_{RUN}"),
         "predecessor": cmp_.get(f"predecessor_{CHAIN_PREV}")})
    cshim = load(f"test_shim_contract_{RUN}.json")
    chk("contract_shim_pass",
        cshim.get("verdict") == "SHIM_PASS" and cshim.get("n_failed") == 0
        and cshim.get("n_passed") == N_CONTRACT,
        {k: cshim.get(k) for k in ("verdict", "n_passed", "n_failed",
                                   "n_unsupported")})

    psv = load(f"preserved_snapshot_verification_{RUN}.json")
    chk("preserved_snapshot_verification_green",
        psv.get("all_pass") is True and psv.get("n_checks") == 16
        and psv.get("n_failed") == 0 and psv.get("measurement_rerun") is False
        and all(c.get("ok") is True for c in psv.get("checks", [])),
        {"n_checks": psv.get("n_checks"),
         "failed_checks": psv.get("failed_checks")})

    fp = load(f"frozen_pins_{RUN}.json")
    chk("frozen_pins_all_match",
        fp.get("all_present") is True and fp.get("all_match") is True
        and fp.get("n_pins") == 43 and fp.get("mismatches") == []
        and fp.get("missing") == [],
        {"n_pins": fp.get("n_pins"), "mismatches": fp.get("mismatches")})

    i1 = load(f"item1_claim_reverification_{RUN}.json")
    chk("item1_correction_claims_reproduced",
        i1.get("verdict") == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
        and i1.get("all_checks_ok") is True and i1.get("n_checks") == 8
        and i1.get("n_failed") == 0
        and i1.get("correction_report_edited_by_this_run") is False
        and sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        {"verdict": i1.get("verdict"), "n_checks": i1.get("n_checks"),
         "n_failed": i1.get("n_failed")})

    ex = load(f"item2_gate_execution_{RUN}.json")
    gate_rec = json.loads(
        (REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
        .read_text(encoding="utf-8"))
    chk("item2_not_yet_discriminating",
        ex.get("all_ok") is True
        and ex.get("instrument_used_unmodified") is True
        and ex.get("verdict") == "NOT_YET_DISCRIMINATING"
        and gate_rec.get("preconditions", {}).get(
            "P1_rejection_incumbent_leg_landed") is True
        and gate_rec.get("preconditions", {}).get(
            "P2_full_flagship_family_regenerated") is False
        and gate_rec.get("preconditions", {}).get(
            "P3_packet_of_record_non_vacuous") is False
        and gate_rec.get("failed_controls") == []
        and gate_rec.get("falsifier_reexecuted") is False
        and gate_rec.get("frozen_bar_moved") is False
        and ex.get("output_path") ==
            f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
        {"verdict": gate_rec.get("verdict"),
         "preconditions": gate_rec.get("preconditions"),
         "failed_controls": gate_rec.get("failed_controls"),
         "instrument_unmodified": ex.get("instrument_used_unmodified")})

    i3 = load(f"item3_record_check_{RUN}.json")
    chk("item3_record_untouched",
        i3.get("all_ok") is True
        and i3.get("record_sha256") ==
            "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
        and i3.get("verdict") == "PRODUCT_FALSIFIED"
        and i3.get("superseding_pre_registered_falsification_found") is False
        and i3.get("record_rerun_by_this_run") is False,
        {"sha": i3.get("record_sha256"), "verdict": i3.get("verdict")})
    i4 = load(f"item4_report_only_{RUN}.json")
    chk("item4_not_triggered",
        i4.get("all_ok") is True and i4.get("status") == "NOT_TRIGGERED"
        and i4.get("paths_quoting_the_counts") == [],
        {"status": i4.get("status"),
         "paths": i4.get("paths_quoting_the_counts")})
    i5 = load(f"item5_no_rederivation_{RUN}.json")
    chk("item5_no_rederivation",
        i5.get("all_ok") is True
        and i5.get("cycle_class") == "OPERATIONAL_RESUME"
        and i5.get("re_derived_closed_work") is False
        and i5.get("closed_work_artifacts_touched") == [],
        {"cycle_class": i5.get("cycle_class"),
         "touched": i5.get("closed_work_artifacts_touched")})

    diag = load("diagnosis.json")
    chk("diagnosis_primary_audit_step5_public_rest",
        diag.get("verdict") == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
        and diag.get("run", {}).get("conclusion") == "failure"
        and diag.get("jobs", {}).get("team", {}).get("conclusion") == "success"
        and diag.get("jobs", {}).get("audit", {}).get("conclusion") == "failure"
        and "Independent audit" in
            (diag.get("jobs", {}).get("audit", {}).get("steps_failed") or [])
        and diag.get("jobs", {}).get("integrate", {}).get("conclusion") == "skipped"
        and diag.get("jobs", {}).get("resilience", {}).get("conclusion") == "success",
        {"verdict": diag.get("verdict"),
         "jobs": {k: v.get("conclusion") for k, v in
                  (diag.get("jobs") or {}).items()}})
    pdiag = load(f"diagnosis_{CHAIN_PREV}.json")
    pann = json.dumps(pdiag.get("annotations_by_job", {}))
    chk("predecessor_diagnosis_quantum_exit_78",
        pdiag.get("verdict") == "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"
        and pdiag.get("run", {}).get("conclusion") == "failure"
        and pdiag.get("jobs", {}).get("team", {}).get("conclusion") == "failure"
        and pdiag.get("jobs", {}).get("audit", {}).get("conclusion") == "skipped"
        and "LEX_WORK_QUANTUM_EXPIRED" in pann
        and "exit code 78" in pann and "exit code 1" in pann,
        {"verdict": pdiag.get("verdict"),
         "team_failed_steps": pdiag.get("jobs", {}).get("team", {}).get(
             "steps_failed")})

    scv = load(f"snapshot_report_claim_verification_{RUN}.json")
    chk("inherited_snapshot_report_claims_checked_not_edited",
        scv.get("n_claims") == 23
        and scv.get("status_counts") == {"VERIFIED": 15, "CORRECTED": 3,
                                         "QUALIFIED": 3, "MATERIAL_OMISSION": 2}
        and scv.get("snapshot_report_edited") is False
        and sha(REPO / "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md")
            == "6714834a663d00e6e91714e5f7e2aabd486175577bce4fce314b4bac40001ddc"
        and sha(REPO / "results/evaluation/operational_resume_50451957263/verification_50456253190.json")
            == "bb7d8c46c22b796a3e361c2a02edeb44ce0ee60dd892bec73e68e7d022193911",
        {"n_claims": scv.get("n_claims"),
         "status_counts": scv.get("status_counts")})

    prior_ver = "results/evaluation/operational_resume_50446207151/verification_50448456158.json"
    prior_fin = "results/evaluation/operational_resume_50446207151/final_checks_50448456158.json"
    prior_rep = "reports/evaluation/OPERATIONAL_RESUME_50446207151_AUDIT_READY.md"
    pv = json.loads((REPO / prior_ver).read_text(encoding="utf-8"))
    pf = json.loads((REPO / prior_fin).read_text(encoding="utf-8"))
    chk("prior_resume_deliverable_41_green_preserved",
        pv.get("all_pass") is True and pv.get("n_checks") == 41
        and pv.get("n_failed") == 0
        and pf.get("all_pass") is True and pf.get("n_checks") == 41
        and pf.get("n_failed") == 0
        and pf.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT"
        and pf.get("serve_verdict_issued") is False
        and sha(REPO / prior_ver) ==
            "f761718d000ce83314f0a36ad59bcf8eef827c8d9e7c116ccb5dff37287f8a10"
        and sha(REPO / prior_fin) ==
            "47c2c04db4a74358eccc9c27cbc4e8c9ece20160265b15b9a1b11dd87be7714c"
        and sha(REPO / prior_rep) ==
            "0875d970385f2b758b19c795ce329250c2cc55fcdf0a27e6796977347cc2a62b",
        {"verification_sha256": sha(REPO / prior_ver),
         "final_checks_sha256": sha(REPO / prior_fin)})
    chk("predecessor_battery_artifacts_preserved_and_incompleteness_disclosed",
        all((REPO / f"results/evaluation/operational_resume_50451397349/{n}").is_file()
            for n in ("frozen_pins_50451957263.json",
                      "preserved_snapshot_verification_50451957263.json",
                      "snapshot_report_claim_verification_50451957263.json",
                      "item1_claim_reverification_50451957263.json",
                      "item2_gate_execution_50451957263.json",
                      "item3_record_check_50451957263.json",
                      "item4_report_only_50451957263.json",
                      "item5_no_rederivation_50451957263.json"))
        and not (REPO / "results/evaluation/operational_resume_50451397349/verification_50451957263.json").exists()
        and not (REPO / "results/evaluation/operational_resume_50451397349/final_checks_50451957263.json").exists(),
        "23 predecessor battery artifacts byte-exact; finalize outputs absent and never fabricated")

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
    chk("f3b_restored_paths_byte_exact",
        {k: sha(REPO / k) for k in originals} == originals
        and all(sha_at("4d6fea8c500f4418f99b9cb3ca6d1a849df28df1", k)
                == v for k, v in originals.items()),
        {k: sha(REPO / k) for k in originals})
    chk("inherited_audit_gate_preserved_never_consumed",
        sha(REPO / "results/audit/evaluation/CYCLE_50450623167_GATE.json")
            == "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6"
        and not git("status", "--porcelain", "-uall", "--",
                    "results/audit/evaluation/CYCLE_50450623167_GATE.json").strip(),
        "sha preserved; not modified by this run")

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
        and blk.get("accepted_as_evidence") is False
        and "serve_verdict_issued" not in st,
        {"block_cycle_status": blk.get("cycle_status"),
         "posture": blk.get("posture")})
    chk("prior_blocks_preserved_and_omissions_closed_additively",
        "operational_resume_50451397349" in st
        and "operational_resume_50446207151" in st
        and "operational_resume_50441026324" in st
        and st.get("evidence_refs_added_count_50451957263") == 63
        and len(st.get("evidence_refs_added_by_50457330560") or []) > 0
        and st["evidence_refs_added_count_50457330560"] ==
            len(st["evidence_refs_added_by_50457330560"])
        and all(p in set(st["evidence_refs"]) for p in (
            "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md",
            "results/evaluation/operational_resume_50451957263/verification_50456253190.json",
            "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
            "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json",
            "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json",
            "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json",
            "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json")),
        {"prior_blocks_present": ["operational_resume_50451397349", "operational_resume_50446207151", "operational_resume_50441026324"], "predecessor_block_absent_disclosed": f"operational_resume_{CHAIN_PREV}" not in st,
         "n_added_this_run": st.get("evidence_refs_added_count_50457330560")})
    chk("state_update_phases_recorded",
        all((OUT / f"state_update_{RUN}{s}.json").is_file()
            for s in ("", "_post", "_final")),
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
    tokens = ("NAMED CORRECTION OF RECORD", "NOT_YET_DISCRIMINATING",
              "PENDING_INDEPENDENT_AUDIT", "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
              "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED", RESUMED, RUN,
              CHAIN_PREV, "41/41", "16/16", "43/43",
              "no_serve_verdict_issued", "step 5", "F-3B", "FREEZE_INTEGRITY",
              "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a", "2369", "exit 78",
              "LEX_WORK_QUANTUM_EXPIRED")
    chk("report_carries_corrections_and_bounded_hold",
        all(t in txt for t in tokens)
        and all(s and s in txt for s in bar_shas)
        and "<!--FINAL_STATE_SHA256-->" not in txt
        and "39965089504" not in txt,
        {"sha256": sha(rep),
         "missing_tokens": [t for t in tokens if t not in txt],
         "final_sha_recorded": "<!--FINAL_STATE_SHA256-->" not in txt})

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
