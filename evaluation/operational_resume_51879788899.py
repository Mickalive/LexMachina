#!/usr/bin/env python3
"""Operational-resume diagnosis + snapshot audit-readiness verification,
run 51879788899.

Resumes the persisted producer snapshot of run 51874691823 (commit 71d14f10)
WITHOUT restarting or re-deriving any closed measurement (direction v68
ordered item (5)).

WHAT THIS SCRIPT DOES (offline / read-only except one read-only git ls-remote)
-----------------------------------------------------------------------------
1. DIAGNOSIS OF THE ORCHESTRATION FAILURE (run 51874691823)
   Reads the platform evidence committed this run
   (``results/evaluation/orchestration/51879788899_*``) and establishes:
     * the team job failed at ``Run lane cycle`` (exit code 78) because the
       control-plane wrapper's 2700 s work quantum expired
       (``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2500``) followed by
       ``Agent quantum ended cleanly; workflow must snapshot and resume rather
       than hang.``;
     * ``Validate active MVP producer state`` and ``Enforce lane write scope``
       were SKIPPED (so the producer wrote no validation failure and no
       write-scope violation);
     * audit and integrate were SKIPPED (no /audit ref exists for that run);
     * ``Persist team snapshot`` succeeded and the resilience job dispatched
       THIS run from ``cycle/core/evaluation/51874691823/team``.
   Classification: ``AGENT_WORK_QUANTUM_EXPIRED_RC78`` -- a workflow-wrapper
   budget event, NOT a model/provider failure, NOT an evidence failure, NOT a
   validation/write-scope failure, NOT a frozen-bar problem and NOT a
   human-gate decision.

2. PRESERVED VALID WORK / SNAPSHOT AUDIT-READINESS
   Verifies the snapshot 71d14f10 against its parent snapshot 6ef4679c and the
   accepted base ad2568e6:
     * 6ef4679c..71d14f10 has 27 paths and ZERO out-of-scope paths;
     * ad2568e6..71d14f10 has exactly the two previously quarantined minted
       producer-audit paths out of scope, preserved verbatim and never cited as
       an audit gate;
     * the prior resume artifacts (run 51874691823) are complete and pass:
       verdict OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY 17/17,
       state_integrity_gate ALL_CHECKS_PASS 11/11, lane_suite 88/88,
       nested_evidence_refs_guard NESTED_REFS_RESOLVED 0 unresolved,
       write_scope_preflight SCOPE_CLEAN.

3. LANE DELIVERABLE VERIFICATION (direction v68 ordered work, verify not re-derive)
   Re-hashes the pinned deliverable artifacts recorded by prior accepted cycles,
   confirms item (1) correction verdict, item (2) remains
   NOT_YET_DISCRIMINATING on the unchanged product mount head fe3e1030 (same
   commit => same tree => same bytes), item (3) standing falsification record
   unchanged and not re-run, item (4) three NON-BLOCKING required fixes
   recoverable, item (5) no frozen edit / no re-derivation.

Exit codes: 0 all checks hold, 1 at least one check failed, 2 inputs missing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ORCH = REPO / "results" / "evaluation" / "orchestration"
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51879788899.json"

SELF_RUN = 51879788899
FAILED_RUN = 51874691823
PRIOR_RESUMED_RUN = 51873947997
SNAPSHOT_COMMIT = "71d14f1050f2a5715f60e206e5c8aa3dcff7c71f"
PRIOR_SNAPSHOT = "6ef4679cfa55ce0bf7844f94e502c3ffa1121f2b"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
WORKFLOW_BLOB_PIN = "875fab3f584532bd511a0c44003eebf39f3b5de0"
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MINTED = (
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
    "reports/audit/evaluation/CYCLE_51873947997.md",
)

# Pins recorded in state/evaluation.json (cycles 51871290330 / 50370939399) -
# re-hashed here, never overwritten.
PINS = {
    "correction_result": (
        "results/evaluation/v68_correction_of_record/51871290330.json",
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11"),
    "correction_report": (
        "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md",
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86"),
    "item2_gate": (
        "results/evaluation/v68_item2_precondition_gate/50370939399.json",
        "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7"),
    "standing_falsifier": (
        "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592"),
}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def git_ok(*args: str) -> tuple[bool, str]:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr)


def load(name: str) -> dict:
    p = ORCH / name
    if not p.is_file():
        raise SystemExit(f"missing committed platform evidence: {p}")
    return json.loads(p.read_text())


_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s*")


def clean_log_line(ln: str) -> str:
    return _TS.sub("", _ANSI.sub("", ln)).strip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    checks: list[dict] = []

    def check(cid: str, ok: bool, detail) -> bool:
        checks.append({"id": cid, "pass": bool(ok), "detail": detail})
        return bool(ok)

    # ------------------------------------------------- 1. orchestration failure
    jobs = load(f"51879788899_jobs_{FAILED_RUN}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    team = by_name.get("team", {})
    audit = by_name.get("audit", {})
    integ = by_name.get("integrate", {})
    resilience = by_name.get("resilience", {})
    failed_steps = [s["name"] for s in team.get("steps", [])
                    if s.get("conclusion") == "failure"]
    skipped_steps = [s["name"] for s in team.get("steps", [])
                     if s.get("conclusion") == "skipped"]
    check("D1_team_failed_at_run_lane_cycle",
          team.get("conclusion") == "failure" and failed_steps == ["Run lane cycle"],
          {"team_conclusion": team.get("conclusion"), "failed_steps": failed_steps,
           "team_job_id": team.get("id")})
    check("D2_validation_and_write_scope_skipped",
          "Validate active MVP producer state" in skipped_steps
          and "Enforce lane write scope" in skipped_steps,
          {"skipped_steps": skipped_steps,
           "note": "the failure is the agent/wrapper step; no validation or "
                   "write-scope verdict exists for this run"})
    check("D3_audit_and_integrate_skipped",
          audit.get("conclusion") == "skipped" and integ.get("conclusion") == "skipped",
          {"audit": audit.get("conclusion"), "integrate": integ.get("conclusion")})
    check("D4_persist_snapshot_succeeded_and_resilience_succeeded",
          any(s.get("name") == "Persist team snapshot"
              and s.get("conclusion") == "success" for s in team.get("steps", []))
          and resilience.get("conclusion") == "success",
          {"persist_step": next((s for s in team.get("steps", [])
                                 if s.get("name") == "Persist team snapshot"), None),
           "resilience_conclusion": resilience.get("conclusion"),
           "resilience_job_id": resilience.get("id")})

    raw = load(f"51879788899_team_step_raw_{FAILED_RUN}.json")
    cleaned_excerpt = "\n".join(clean_log_line(ln) for ln in raw.get("excerpt", "").splitlines())
    quantum_ok = ("##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2500"
                  in cleaned_excerpt)
    exit78_ok = "Process completed with exit code 78" in cleaned_excerpt
    clean_end_ok = ("Agent quantum ended cleanly; workflow must snapshot and resume "
                    "rather than hang." in cleaned_excerpt)
    check("D5_team_log_shows_quantum_expired_rc78",
          quantum_ok and exit78_ok and clean_end_ok and raw.get("log_sha256")
          and raw.get("log_bytes", 0) > 0,
          {"quantum_expired": quantum_ok, "exit_code_78": exit78_ok,
           "clean_end_message": clean_end_ok,
           "log_sha256": raw.get("log_sha256"), "log_bytes": raw.get("log_bytes"),
           "needle_offset": raw.get("needle_offset")})

    resil_raw = load(f"51879788899_resilience_raw_{FAILED_RUN}.json")
    rlines = [clean_log_line(ln) for ln in resil_raw.get("matching_lines", [])]
    want_dispatch = (f"Operational recovery dispatched from snapshot "
                     f"cycle/core/evaluation/{FAILED_RUN}/team")
    check("D6_resilience_dispatched_resume_from_this_snapshot",
          want_dispatch in rlines
          and "Core finalizer: team=failure audit=skipped integrate=skipped" in rlines,
          {"observed": rlines, "expected_dispatch": want_dispatch,
           "log_sha256": resil_raw.get("log_sha256")})

    author = git("show", "-s", "--format=%an", SNAPSHOT_COMMIT).strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).strip()
    check("D7_snapshot_commit_authorship",
          author == "lex-evaluation-team"
          and subject == f"evaluation cycle {FAILED_RUN} repair 0",
          {"commit": SNAPSHOT_COMMIT, "author": author, "subject": subject})

    # delta from prior snapshot (51874691823's own additions)
    delta_prior = [ln for ln in git("diff", "--name-only",
                                    PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                   if ln.strip()]
    def in_scope(p: str) -> bool:
        return (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
                or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
                or p == "state/evaluation.json" or p.startswith("data/evaluation/"))
    prior_out = sorted(p for p in delta_prior if not in_scope(p))
    check("D8_snapshot_delta_vs_prior_snapshot_all_in_scope",
          len(delta_prior) == 27 and not prior_out,
          {"n_delta_paths": len(delta_prior), "out_of_scope": prior_out})

    delta_base = [ln for ln in git("diff", "--name-only",
                                   ACCEPTED_BASE, SNAPSHOT_COMMIT).splitlines()
                  if ln.strip()]
    base_out = sorted(p for p in delta_base if not in_scope(p))
    check("D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
          base_out == sorted(MINTED) and all((REPO / p).is_file() for p in MINTED),
          {"n_delta_paths": len(delta_base), "out_of_scope": base_out,
           "preserved_verbatim": {p: (REPO / p).is_file() for p in MINTED}})

    audit_ref_ok, audit_ref_out = git_ok(
        "ls-remote", "--heads", "origin",
        f"refs/heads/cycle/core/evaluation/{FAILED_RUN}/audit")
    audit_ref_exists = audit_ref_ok and audit_ref_out.strip() != ""
    check("D10_no_audit_ref_for_failed_run", not audit_ref_exists,
          {"ref": f"cycle/core/evaluation/{FAILED_RUN}/audit",
           "lsremote_stdout": audit_ref_out.strip()})

    state_obj = json.loads((REPO / "state" / "evaluation.json").read_text())
    minted_gate = f"results/audit/evaluation/CYCLE_{PRIOR_RESUMED_RUN}_GATE.json"
    GATE_KEYS = {"gate", "gate_path", "audit_gate", "accepted_gate",
                 "gate_of_record", "audit_gate_path", "evidence_gate"}
    cited_locations: list[str] = []

    def _walk(node, path="$") -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in GATE_KEYS and isinstance(v, str) and minted_gate in v:
                    cited_locations.append(f"{path}.{k}")
                _walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                if isinstance(v, str) and minted_gate in v and path.endswith("evidence_refs"):
                    cited_locations.append(f"{path}[{i}]")
                _walk(v, f"{path}[{i}]")

    _walk(state_obj)
    check("Q1_state_does_not_cite_minted_gate_as_audit",
          not cited_locations,
          {"cited": bool(cited_locations), "cited_locations": cited_locations,
           "accepted_run_id": state_obj.get("accepted_run_id")})

    resume_block = state_obj.get("operational_resume_51874691823", {})
    check("Q2_prior_resume_state_block_present_and_pending",
          resume_block.get("run_id") == FAILED_RUN
          and resume_block.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
          and resume_block.get("accepted_as_evidence") is False
          and resume_block.get("audit_status") == "PENDING_INDEPENDENT_AUDIT",
          {"run_id": resume_block.get("run_id"),
           "status": resume_block.get("status"),
           "audit_status": resume_block.get("audit_status"),
           "accepted_as_evidence": resume_block.get("accepted_as_evidence")})

    # --------------------------------- 2. prior snapshot work completeness
    prior_res = json.loads((REPO / "results/evaluation/operational_resume/51874691823.json").read_text())
    check("S1_prior_resume_result_complete_and_passing",
          prior_res.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_res.get("exit_code") == 0
          and prior_res.get("n_checks") == 17 and prior_res.get("n_failed") == 0,
          {"verdict": prior_res.get("verdict"), "n_checks": prior_res.get("n_checks"),
           "n_passed": prior_res.get("n_passed"), "n_failed": prior_res.get("n_failed")})

    prior_report = REPO / "reports/evaluation/OPERATIONAL_RESUME_51873947997_AUDIT_READY.md"
    check("S2_prior_resume_report_present",
          prior_report.is_file() and prior_report.stat().st_size > 0,
          {"path": str(prior_report.relative_to(REPO)),
           "bytes": prior_report.stat().st_size if prior_report.is_file() else 0,
           "sha256": sha256(prior_report) if prior_report.is_file() else None})

    integrity = json.loads((REPO / "results/evaluation/state_integrity_gate/51874691823.json").read_text())
    check("S3_prior_state_integrity_gate_passed",
          integrity.get("verdict") == "ALL_CHECKS_PASS"
          and integrity.get("exit_code") == 0
          and integrity.get("n_failed") == 0,
          {"verdict": integrity.get("verdict"),
           "n_passed": integrity.get("n_passed"), "n_checks": integrity.get("n_checks")})

    suite = json.loads((REPO / "results/evaluation/lane_suite/51874691823.json").read_text())
    check("S4_prior_lane_suite_passed",
          suite.get("overall_pass") is True and suite.get("n_failed") == 0
          and suite.get("n_passed") == 88,
          {"overall_pass": suite.get("overall_pass"),
           "n_passed": suite.get("n_passed"), "n_failed": suite.get("n_failed")})

    nested = json.loads((REPO / "results/evaluation/orchestration/51874691823_nested_evidence_refs.json").read_text())
    check("S5_prior_nested_refs_guard_resolved",
          nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and nested.get("n_unresolved") == 0
          and nested.get("n_top_level_unresolved") == 0,
          {"verdict": nested.get("verdict"), "n_unresolved": nested.get("n_unresolved")})

    preflight_prior = json.loads((REPO / "results/evaluation/orchestration/51874691823_preflight_live.json").read_text())
    check("S6_prior_write_scope_preflight_clean",
          preflight_prior.get("verdict") == "SCOPE_CLEAN"
          and preflight_prior.get("n_violations") == 0,
          {"verdict": preflight_prior.get("verdict"),
           "n_violations": preflight_prior.get("n_violations"),
           "pinned_workflow_blob": preflight_prior.get("pinned_workflow_blob"),
           "observed_workflow_blob": preflight_prior.get("observed_workflow_blob")})

    # --------------------------- 3. lane deliverable verification (no re-run)
    pin_detail = {}
    for key, (rel, want) in PINS.items():
        p = REPO / rel
        got = sha256(p) if p.is_file() else None
        pin_detail[key] = {"path": rel, "expected": want, "observed": got,
                           "match": got == want}
    check("V1_pinned_deliverable_artifacts_unchanged",
          all(v["match"] for v in pin_detail.values()), pin_detail)

    corr = json.loads((REPO / PINS["correction_result"][0]).read_text())
    check("V2_item1_correction_verdict_still_confirmed",
          corr.get("verdict") == "CORRECTION_AND_RESUME_CONFIRMED"
          and corr.get("exit_code") == 0
          and corr.get("n_claims_ok") == corr.get("n_claims")
          and corr.get("n_controls_holding") == corr.get("n_controls")
          and corr.get("falsifier_reexecuted") is False,
          {"verdict": corr.get("verdict"),
           "claims": f"{corr.get('n_claims_ok')}/{corr.get('n_claims')}",
           "controls": f"{corr.get('n_controls_holding')}/{corr.get('n_controls')}",
           "falsifier_reexecuted": corr.get("falsifier_reexecuted")})

    gate = json.loads((REPO / PINS["item2_gate"][0]).read_text())
    mount_head = subprocess.run(["git", "rev-parse", "HEAD"],
                                cwd="/tmp/lex_accepted/product", capture_output=True,
                                text=True).stdout.strip()
    mount_ok = mount_head == gate.get("product_mount_head") == GATE_MOUNT_HEAD
    check("V3_item2_gate_carried_forward_on_unchanged_mount",
          mount_ok and gate.get("verdict") == "NOT_YET_DISCRIMINATING"
          and gate.get("preconditions", {}).get("P2_full_flagship_family_regenerated") is False
          and gate.get("preconditions", {}).get("P3_packet_of_record_non_vacuous") is False
          and gate.get("falsifier_reexecuted") is False,
          {"mount_head_observed": mount_head,
           "mount_head_pinned_by_gate": gate.get("product_mount_head"),
           "state_pin": GATE_MOUNT_HEAD,
           "same_commit_same_tree_same_bytes": mount_ok,
           "verdict": gate.get("verdict"),
           "preconditions": gate.get("preconditions")})

    reruns = []
    for run in (FAILED_RUN, SELF_RUN):
        for rel in (
            f"results/evaluation/fast_mvp_current_head_ca_falsifier/{run}.json",
            f"results/evaluation/d2_path_scope_probe/{run}.json",
            f"results/evaluation/v68_item2_precondition_gate/{run}.json",
            f"results/evaluation/fast_mvp_retrieval_recall_benchmark/{run}.json",
        ):
            if (REPO / rel).exists():
                reruns.append(rel)
    check("V4_no_falsifier_or_probe_rerun_by_failed_or_current_cycle",
          not reruns,
          {"unexpected_new_measurement_artifacts": reruns,
           "standing_record": PINS["standing_falsifier"][0]})

    pg = Path("/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json")
    fixes = json.loads(pg.read_text()).get("required_fixes", []) if pg.is_file() else []
    check("V5_item4_three_non_blocking_fixes_recoverable",
          len(fixes) == 3 and all("NON-BLOCKING" in f for f in fixes),
          {"n_required_fixes": len(fixes),
           "all_non_blocking": all("NON-BLOCKING" in f for f in fixes),
           "gate_sha256": sha256(pg) if pg.is_file() else None})

    # ----------------------------------- 4. live write-scope preflight
    pre = subprocess.run(
        [sys.executable, "-m", "evaluation.write_scope_preflight",
         "--lane", "evaluation",
         "--out", "results/evaluation/orchestration/51879788899_preflight_live.json"],
        cwd=REPO, capture_output=True, text=True)
    pre_out = REPO / "results/evaluation/orchestration/51879788899_preflight_live.json"
    pre_rec = json.loads(pre_out.read_text()) if pre_out.is_file() else {}
    check("P1_live_write_scope_preflight_clean",
          pre.returncode == 0 and pre_rec.get("verdict") == "SCOPE_CLEAN",
          {"returncode": pre.returncode, "verdict": pre_rec.get("verdict"),
           "n_violations": pre_rec.get("n_violations"),
           "violations": pre_rec.get("violations"),
           "pinned_workflow_blob": pre_rec.get("pinned_workflow_blob"),
           "observed_workflow_blob": pre_rec.get("observed_workflow_blob"),
           "workflow_rule_current": pre_rec.get("workflow_rule_current")})

    st = json.loads((REPO / "state" / "evaluation.json").read_text())
    check("S7_state_satisfies_workflow_validate_step",
          st.get("direction_version") == 68 and st.get("cycle_status") != "INITIALIZED",
          {"direction_version": st.get("direction_version"),
           "cycle_status": st.get("cycle_status")})

    failed = [c["id"] for c in checks if not c["pass"]]
    verdict = ("OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
               if not failed else "RESUME_VERIFICATION_FAILED")
    record = {
        "schema": "lex-evaluation-operational-resume/1",
        "lane": "evaluation",
        "run_id": SELF_RUN,
        "resumed_run_id": FAILED_RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": verdict,
        "exit_code": 0 if not failed else 1,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "failure_class": {
            "name": "AGENT_WORK_QUANTUM_EXPIRED_RC78",
            "mechanism": (
                "run 51874691823 team job ran to the wrapper's 2700-second work "
                "quantum; the wrapper logged LEX_WORK_QUANTUM_EXPIRED seconds=2700 "
                "pid=2500, then 'Agent quantum ended cleanly; workflow must snapshot "
                "and resume rather than hang.', and the step exited 78. All producer "
                "artifacts had already been written and their checks passed before "
                "expiry; Persist team snapshot succeeded and resilience dispatched "
                "this resume from cycle/core/evaluation/51874691823/team."
            ),
            "not": ("not a model/provider failure, not an evidence failure, not a "
                    "validation or write-scope failure (those steps were skipped), "
                    "not a frozen-bar problem and not a human-gate decision"),
            "known_control_plane_class": (
                "factory-wide requirement 6 records rc 78 LEX_WORK_QUANTUM_EXPIRED "
                "as a workflow-budget route-around, not a product/evidence verdict"
            ),
        },
        "chain_context": {
            "51873947997": "prior original run: team failed at Enforce lane write scope "
                           "(producer-minted auditor namespace); audited in run 51874691823",
            "51874691823": "team snapshot complete and passing, but team step failed at "
                           "Run lane cycle with LEX_WORK_QUANTUM_EXPIRED (exit 78); "
                           "validation/write-scope skipped, audit/integrate skipped",
            "51879788899": "this operational resume of 51874691823; no restart, no "
                           "new measurement",
        },
        "preserved_valid_work": {
            "accepted_base_commit": ACCEPTED_BASE,
            "prior_snapshot_commit": PRIOR_SNAPSHOT,
            "snapshot_commit": SNAPSHOT_COMMIT,
            "snapshot_delta_vs_prior_snapshot_paths": len(delta_prior),
            "snapshot_delta_vs_accepted_base_paths": len(delta_base),
            "out_of_scope_paths_preserved_as_quarantined": list(MINTED),
            "restart_avoided": True,
            "prior_resume_verdict": prior_res.get("verdict"),
        },
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "no_universal_174k_benchmarks": True,
        "no_frozen_edits": True,
        "no_bar_movement": True,
        "serve_verdict_issued": False,
        "claim_ceiling": (
            "Operational-resume diagnosis, snapshot completeness verification and "
            "write-scope preflight only. Measures no product quality, moves no bar, "
            "issues no serve verdict and adds no acceptance; this run is "
            "PENDING_INDEPENDENT_AUDIT and the quarantined producer-minted audit "
            "pair from run 51873947997 confers nothing."
        ),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": verdict, "n_checks": len(checks),
                      "n_failed": len(failed), "failed": failed,
                      "out": str(out.relative_to(REPO))}, sort_keys=True))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
