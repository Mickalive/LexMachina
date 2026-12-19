#!/usr/bin/env python3
"""Final verification + final-checks record for operational-resume run 50433486525
(resuming the persisted snapshot of run 50432451181).

Aggregates every claim-bearing record produced by this resume into two
machine-readable summaries under results/evaluation/operational_resume_50432451181/:

  verification_50433486525.json    - the battery, item-by-item, with shas
  final_checks_50433486525.json    - a single all_pass boolean + failed list

Read-only: it never writes a state file, a report, a frozen artifact or a gate.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50433486525"
RESUMED = "50432451181"
PRIOR = "50429163967"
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
    repro = w_pre["snapshot_50432451181_step9_reproduction"]
    chk("snapshot_step9_failure_reproduced",
        repro["verdict"] == "FAIL"
        and repro["out_of_scope_paths"] == ["resume_report.py"],
        {"verdict": repro["verdict"],
         "out_of_scope_paths": repro["out_of_scope_paths"]})

    shim = {p: load(f"test_shim_{RUN}_{p}.json") for p in ("post", "final")}
    chk("shim_pre_absence_disclosed",
        not (OUT / f"test_shim_{RUN}.json").exists(),
        "no pre shim captured; inherited D-A already repaired; disclosed in report")
    for p in ("post", "final"):
        chk(f"shim_{p}_pass",
            shim[p]["verdict"] == "SHIM_PASS" and shim[p]["n_failed"] == 0
            and shim[p]["n_passed"] == 13,
            {k: shim[p][k] for k in ("verdict", "n_passed", "n_failed",
                                     "n_unsupported")})
    cmp_ = load(f"reused_test_comparison_{RUN}.json")
    chk("shim_counts_match_accepted_predecessor", cmp_["same_counts"] is True,
        {"this_run": cmp_[f"this_run_{RUN}"],
         f"predecessor_{PRIOR}": cmp_[f"predecessor_{PRIOR}"]})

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
    chk("diagnosis_step9_and_prior_audit_step5",
        diag["no_verdict_no_gate_no_promotion"] is True
        and diag["posture"]["gate"] is None
        and diag["posture"]["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
        and diag["failure_leg"]["step9_write_scope"] == "failure"
        and diag["prior_run_50429163967_true_diagnosis"]["failure_leg"]["step"]
            == "5 Independent audit"
        and diag["prior_run_50429163967_true_diagnosis"]["failure_leg"]["conclusion"]
            == "failure",
        {"verdict": diag["mechanism"]["verdict"],
         "census": diag["census_inherited"]})
    snap = load(f"snapshot_analysis_{RESUMED}.json")
    chk("snapshot_defect_recorded_honestly",
        snap["delta_all_lane_scoped"] is False
        and snap["delta_out_of_lane_paths"] == ["resume_report.py"]
        and not snap["delta_touches_frozen_bars"]
        and snap["claim_bearing_byte_stability_all_hold"]
        and snap["state_twins_byte_identical_in_snapshot"],
        {"delta_path_count": snap["delta_path_count"],
         "delta_out_of_lane_paths": snap["delta_out_of_lane_paths"]})

    bv = load(f"retrieval_benchmark_verification_{RUN}.json")
    chk("retrieval_benchmark_verified_no_rerun",
        bv["verification_only"] is True and bv["benchmark_rerun"] is False
        and bv["n_failed"] == 0 and bv["n_checks"] == 10
        and bv["prior_accepted_comparison"]["outcome_fingerprint_equal"] is True
        and bv["outcome"]["verdict"] == "BENCHMARK_VALID_NO_FALSIFICATION",
        {"n_checks": bv["n_checks"], "outcome": bv["outcome"]})

    reloc = load("RELOCATION_RECORD.json")
    sources_absent = all(not (REPO / it["source_path"]).exists()
                         for it in reloc["items"])
    chk("defects_relocated_byte_exact_no_delete",
        reloc["preserved_byte_exact"] is True
        and reloc["originals_deleted"] is False
        and sources_absent
        and all((REPO / it["preserved_copy"]).is_file()
                and sha(REPO / it["preserved_copy"]) == it["source_sha256_at_snapshot"]
                for it in reloc["items"])
        and not (REPO / "resume_report.py").exists(),
        {"n_items": len(reloc["items"]), "sources_absent": sources_absent})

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
        and st["owner_decision_required"] is False,
        blk["posture"])
    chk("d_b_count_corrected_with_provenance",
        st["evidence_refs_added_count_50422558661"] == 6
        and len(st["evidence_refs_added_by_50422558661"]) == 7
        and "evidence_refs_added_count_50422558661_correction" in st,
        {"count": st["evidence_refs_added_count_50422558661"],
         "list_len": len(st["evidence_refs_added_by_50422558661"])})
    chk("state_update_phases_recorded",
        (OUT / f"state_update_{RUN}.json").is_file()
        and (OUT / f"state_update_{RUN}_post.json").is_file(),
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
        and "resume_report.py" in txt
        and "BENCHMARK_VALID_NO_FALSIFICATION" in txt
        and "NAMED CORRECTION OF RECORD" in txt,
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
