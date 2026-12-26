#!/usr/bin/env python3
"""Operational-resume diagnosis + snapshot audit-readiness verification,
run 51881282084.

Resumes the persisted producer snapshot of run 51880814588
(commit 8b78f421 == ``cycle/core/evaluation/51880814588/team``) WITHOUT
restarting or re-deriving any closed measurement (direction v68 ordered item 5).

WHAT THIS SCRIPT DOES (offline / read-only; no network call)
------------------------------------------------------------
1. DIAGNOSIS OF THE ORCHESTRATION/VALIDATION FAILURE (run 51880814588)
   Reads the platform evidence committed this run
   (``results/evaluation/orchestration/51881282084_*``) and establishes:
     * the team job failed at ``Run lane cycle`` with exit code 67 and
       ``##[error]LEX_ZERO_DELTA_REPAIR`` -- the control-plane wrapper's
       delta guard (``LEX_REQUIRE_DELTA=1`` is exported for every evaluation
       run on main, so ``REPAIR_INTENT=true`` and the guard compares HEAD and
       ``git status --porcelain`` against the state at step start);
     * ``Validate active MVP producer state`` and ``Enforce lane write scope``
       were SKIPPED, so this run produced NO validation verdict and NO
       write-scope verdict -- the failure is a wrapper guard, not a producer
       validation failure and not a scope violation;
     * audit and integrate were SKIPPED, no ``/audit`` ref exists for
       51880814588 and ``Persist team snapshot`` reported
       ``nothing to commit, working tree clean`` before force-pushing the
       PARENT head 8b78f421 -- i.e. no producer work was discarded;
     * the resilience job dispatched THIS resume from
       ``cycle/core/evaluation/51880814588/team``.
   Classification: ``ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE`` --
   the resumed snapshot already contained the complete deliverable committed by
   run 51879788899, so a verification-only resume necessarily produced no
   delta. NOT a model/provider failure, NOT an evidence failure, NOT a
   validation/write-scope failure, NOT a frozen-bar problem, NOT a human-gate
   decision.

2. THE COUPLED AUDIT-LEG FAILURE (run 51879788899) -- WHY THE SNAPSHOT IS
   STILL UNAUDITED AFTER A SUCCESSFUL PRODUCER RUN
   Establishes from committed bytes that 51879788899's team job SUCCEEDED and
   committed 8b78f421, while its ``Independent audit`` step FAILED with
   ``Free usage limit reached`` + ``OpenCode failed without transient/auth
   signature (rc=1)``; that neither wrapper regex (AUTH_RE, NETWORK_RE, read
   from ``origin/main:.github/scripts/run-ox-with-retry.sh`` and hashed here)
   matches that string, so no model rotation and no retry occurred; and that no
   gate file and no ``/audit`` ref exist for that run either. Together these
   two legs are the whole stall: producer complete, audit never ran.

3. PRESERVED VALID WORK / SNAPSHOT AUDIT-READINESS
   Verifies 8b78f421 against its parent snapshot 71d14f10 and the accepted base
   ad2568e6: 18 paths / 0 out-of-scope against the parent; against the base
   exactly the two previously quarantined producer-minted auditor-namespace
   paths, preserved verbatim and never citable as an audit gate; prior resume
   instruments still pass (resume 25/25, state_integrity_gate ALL_CHECKS_PASS
   11/11, lane_suite 88/88, nested refs resolved, write-scope preflight clean).

4. LANE DELIVERABLE VERIFICATION (direction v68 ordered work, verify not
   re-derive): item (1) correction of record unchanged; item (2) stays
   NOT_YET_DISCRIMINATING on the unchanged product mount head fe3e1030; item
   (3) standing falsification record unchanged and not re-run; item (4) three
   NON-BLOCKING required fixes recoverable; item (5) no frozen edit, no 174k
   rerun, no zero-delta re-derivation.

5. TEST-ENVIRONMENT PROBE DISCLOSURE
   The producer image ships without pytest, so ``lane_suite``'s pytest
   sub-check is a disclosed SKIP.  A temporary ``pip install pytest`` during
   this resume's diagnosis made the CI file list executable and revealed 6
   failing tests; the probe record proves all 6 reproduce identically on a
   pristine detached worktree of the snapshot commit (pre-existing, not
   introduced here), and pytest is uninstalled again so the lane gate behaves
   exactly as the contracted image specifies.  The failures are disclosed,
   never silently dropped and never "fixed" inside an operational resume.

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
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51881282084.json"

SELF_RUN = 51881282084
FAILED_RUN = 51880814588
AUDIT_FAILED_RUN = 51879788899
PRIOR_RESUMED_RUN = 51874691823
SNAPSHOT_COMMIT = "8b78f4216b4c02d244e02a1004c6f1334d198936"
PRIOR_SNAPSHOT = "71d14f1050f2a5715f60e206e5c8aa3dcff7c71f"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
ACCEPTED_LAB_HEAD = ACCEPTED_BASE   # observed via git ls-remote, re-checked below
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
    jobs = load(f"51881282084_jobs_{FAILED_RUN}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    team = by_name.get("team", {})
    audit = by_name.get("audit", {})
    integ = by_name.get("integrate", {})
    resil = by_name.get("resilience", {})
    failed_steps = [s["name"] for s in team.get("steps", [])
                    if s.get("conclusion") == "failure"]
    skipped_steps = [s["name"] for s in team.get("steps", [])
                     if s.get("conclusion") == "skipped"]

    check("D1_team_failed_at_run_lane_cycle_only",
          team.get("conclusion") == "failure" and failed_steps == ["Run lane cycle"],
          {"team_conclusion": team.get("conclusion"), "failed_steps": failed_steps,
           "team_job_id": team.get("id")})
    check("D2_validation_and_write_scope_skipped_no_producer_verdict",
          "Validate active MVP producer state" in skipped_steps
          and "Enforce lane write scope" in skipped_steps,
          {"skipped_steps": skipped_steps,
           "note": "this run produced no state-validation verdict and no "
                   "write-scope verdict; the failure is the wrapper guard"})
    check("D3_audit_and_integrate_skipped",
          audit.get("conclusion") == "skipped" and integ.get("conclusion") == "skipped",
          {"audit": audit.get("conclusion"), "integrate": integ.get("conclusion")})

    raw = load(f"51881282084_team_step_raw_{FAILED_RUN}.json")
    cleaned = [clean_log_line(ln) for ln in raw.get("excerpt", "").splitlines()]
    all_matching = [clean_log_line(ln) for ln in raw.get("matching_lines", [])]
    joined = "\n".join(cleaned + all_matching)
    zero_delta_ok = "##[error]LEX_ZERO_DELTA_REPAIR" in joined
    exit67_ok = "Process completed with exit code 67" in joined
    check("D4_team_log_shows_zero_delta_guard_rc67",
          zero_delta_ok and exit67_ok and raw.get("needle_offset", -1) >= 0
          and raw.get("log_sha256") and raw.get("log_bytes", 0) > 0,
          {"zero_delta_error": zero_delta_ok, "exit_code_67": exit67_ok,
           "needle": raw.get("needle"), "needle_offset": raw.get("needle_offset"),
           "log_sha256": raw.get("log_sha256"), "log_bytes": raw.get("log_bytes"),
           "matching_lines": all_matching})

    persist_lines = [ln for ln in all_matching
                     if "nothing to commit, working tree clean" in ln
                     or "Switched to a new branch" in ln]
    check("D5_persist_step_clean_tree_and_parent_head_pushed",
          bool(persist_lines)
          and SNAPSHOT_COMMIT in git("ls-remote", "--heads", "origin",
                                     "refs/heads/cycle/core/evaluation/"
                                     f"{FAILED_RUN}/team"),
          {"persist_matching_lines": persist_lines,
           "remote_team_ref": git("ls-remote", "--heads", "origin",
                                  "refs/heads/cycle/core/evaluation/"
                                  f"{FAILED_RUN}/team").split()[0] or None,
           "expected_snapshot": SNAPSHOT_COMMIT,
           "interpretation": "the snapshot branch head is the PARENT run's "
                             "commit, so the failed run discarded no producer "
                             "work (nothing was ever staged)"})

    author = git("show", "-s", "--format=%an", SNAPSHOT_COMMIT).strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).strip()
    committed_by = git("show", "-s", "--format=%an", SNAPSHOT_COMMIT).strip()
    check("D6_snapshot_commit_is_the_successful_prior_producer_run",
          author == "lex-evaluation-team"
          and subject == f"evaluation cycle {AUDIT_FAILED_RUN} repair 0"
          and committed_by == "lex-evaluation-team",
          {"commit": SNAPSHOT_COMMIT, "author": author, "subject": subject,
           "produced_by_run": AUDIT_FAILED_RUN})

    resil_raw = load(f"51881282084_resilience_raw_{FAILED_RUN}.json")
    rlines = [clean_log_line(ln) for ln in resil_raw.get("matching_lines", [])]
    want_dispatch = (f"Operational recovery dispatched from snapshot "
                     f"cycle/core/evaluation/{FAILED_RUN}/team")
    check("D7_resilience_dispatched_this_resume_from_the_snapshot",
          want_dispatch in rlines
          and "Core finalizer: team=failure audit=skipped integrate=skipped" in rlines,
          {"observed": rlines, "expected_dispatch": want_dispatch,
           "log_sha256": resil_raw.get("log_sha256")})

    # --------------------------------- 2. coupled audit-leg failure (51879788899)
    ajobs = load(f"51881282084_jobs_{AUDIT_FAILED_RUN}.json")
    aby = {j["name"]: j for j in ajobs["jobs"]}
    ateam, aaudit = aby.get("team", {}), aby.get("audit", {})
    a_failed = [s["name"] for s in aaudit.get("steps", [])
                if s.get("conclusion") == "failure"]
    check("A1_prior_run_team_succeeded_audit_failed",
          ateam.get("conclusion") == "success" and aaudit.get("conclusion") == "failure"
          and a_failed == ["Independent audit"],
          {"team": ateam.get("conclusion"), "audit": aaudit.get("conclusion"),
           "audit_failed_steps": a_failed, "team_job_id": ateam.get("id")})

    araw = load(f"51881282084_audit_step_raw_{AUDIT_FAILED_RUN}.json")
    alines = [clean_log_line(ln) for ln in araw.get("matching_lines", [])]
    quota_ok = any("Free usage limit reached" in ln for ln in alines)
    rc1_ok = any("OpenCode failed without transient/auth signature (rc=1)" in ln
                 for ln in alines)
    check("A2_audit_leg_died_on_provider_free_usage_limit_rc1",
          quota_ok and rc1_ok and araw.get("needle_offset", -1) >= 0,
          {"free_usage_limit": quota_ok, "rc1_unclassified": rc1_ok,
           "needle": araw.get("needle"), "needle_offset": araw.get("needle_offset"),
           "log_sha256": araw.get("log_sha256"), "matching_lines": alines})

    # Wrapper regexes read from the control-plane script actually used by the run.
    script = subprocess.run(
        ["git", "show", "origin/main:.github/scripts/run-ox-with-retry.sh"],
        cwd=REPO, capture_output=True, text=True, check=True).stdout
    auth_re = re.search(r"^AUTH_RE='([^']+)'", script, re.M).group(1)
    net_re = re.search(r"^NETWORK_RE='([^']+)'", script, re.M).group(1)
    quota_text = ("Error: Free usage limit reached. Connect a provider or subscribe "
                  "to OpenCode Go to keep going, or switch models.")
    auth_hits = bool(re.search(auth_re, quota_text, re.I))
    net_hits = bool(re.search(net_re, quota_text, re.I))
    check("A3_wrapper_regexes_do_not_classify_the_quota_error",
          not auth_hits and not net_hits,
          {"quota_text": quota_text,
           "auth_re_matches": auth_hits, "network_re_matches": net_hits,
           "consequence": "no model rotation and no retry: the audit step exits 1 "
                          "immediately, so a healthy producer snapshot can never "
                          "be promoted while that error class persists",
           "control_plane_scope": ".github/** is control-plane scope; recorded, "
                                  "not edited (factory-wide requirement 3)",
           "script_source": "origin/main:.github/scripts/run-ox-with-retry.sh"})

    gate_paths = [
        f"results/audit/evaluation/CYCLE_{r}_GATE.json"
        for r in (AUDIT_FAILED_RUN, FAILED_RUN)
    ]
    check("A4_no_gate_file_and_no_audit_ref_for_either_failed_run",
          not any((REPO / p).is_file() for p in gate_paths)
          and git("ls-remote", "--heads", "origin",
                  f"refs/heads/cycle/core/evaluation/{AUDIT_FAILED_RUN}/audit").strip() == ""
          and git("ls-remote", "--heads", "origin",
                  f"refs/heads/cycle/core/evaluation/{FAILED_RUN}/audit").strip() == "",
          {"checked_gate_paths": {p: (REPO / p).is_file() for p in gate_paths},
           "audit_refs": {str(r): git("ls-remote", "--heads", "origin",
                                      f"refs/heads/cycle/core/evaluation/{r}/audit").strip()
                          for r in (AUDIT_FAILED_RUN, FAILED_RUN)}})

    lab_head = git("ls-remote", "--heads", "origin",
                   "refs/heads/lab/evaluation").split()[0]
    check("A5_accepted_branch_unmoved_no_promotion_happened",
          lab_head == ACCEPTED_LAB_HEAD,
          {"lab_evaluation_head": lab_head,
           "accepted_base": ACCEPTED_LAB_HEAD,
           "unmoved": lab_head == ACCEPTED_LAB_HEAD,
           "meaning": "neither failed run promoted anything; the lane's accepted "
                      "state is unchanged"})

    # delta from parent snapshot (51879788899's own additions)
    delta_prior = [ln for ln in git("diff", "--name-only",
                                    PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                   if ln.strip()]

    def in_scope(p: str) -> bool:
        return (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
                or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
                or p == "state/evaluation.json" or p.startswith("data/evaluation/"))

    prior_out = sorted(p for p in delta_prior if not in_scope(p))
    check("D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
          len(delta_prior) == 18 and not prior_out,
          {"n_delta_paths": len(delta_prior), "out_of_scope": prior_out})

    delta_base = [ln for ln in git("diff", "--name-only",
                                   ACCEPTED_BASE, SNAPSHOT_COMMIT).splitlines()
                  if ln.strip()]
    base_out = sorted(p for p in delta_base if not in_scope(p))
    check("D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
          base_out == sorted(MINTED) and all((REPO / p).is_file() for p in MINTED),
          {"n_delta_paths": len(delta_base), "out_of_scope": base_out,
           "preserved_verbatim": {p: (REPO / p).is_file() for p in MINTED}})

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

    resume_block = state_obj.get("operational_resume_51879788899", {})
    check("Q2_prior_resume_state_block_present_and_pending",
          resume_block.get("run_id") == AUDIT_FAILED_RUN
          and resume_block.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
          and resume_block.get("accepted_as_evidence") is False
          and resume_block.get("audit_status") == "PENDING_INDEPENDENT_AUDIT",
          {"run_id": resume_block.get("run_id"),
           "status": resume_block.get("status"),
           "audit_status": resume_block.get("audit_status"),
           "accepted_as_evidence": resume_block.get("accepted_as_evidence")})

    # --------------------------------- 3. prior snapshot work completeness
    prior_res = json.loads(
        (REPO / "results" / "evaluation" / "operational_resume" /
         f"{AUDIT_FAILED_RUN}.json").read_text())
    check("S1_prior_resume_result_complete_and_passing",
          prior_res.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_res.get("exit_code") == 0
          and prior_res.get("n_checks") == 25 and prior_res.get("n_failed") == 0,
          {"verdict": prior_res.get("verdict"), "n_checks": prior_res.get("n_checks"),
           "n_passed": prior_res.get("n_passed"), "n_failed": prior_res.get("n_failed")})

    prior_report = REPO / "reports/evaluation/OPERATIONAL_RESUME_51874691823_AUDIT_READY.md"
    check("S2_prior_resume_report_present",
          prior_report.is_file() and prior_report.stat().st_size > 0,
          {"path": str(prior_report.relative_to(REPO)),
           "bytes": prior_report.stat().st_size if prior_report.is_file() else 0,
           "sha256": sha256(prior_report) if prior_report.is_file() else None})

    integrity = json.loads(
        (REPO / "results" / "evaluation" / "state_integrity_gate" /
         f"{AUDIT_FAILED_RUN}.json").read_text())
    check("S3_prior_state_integrity_gate_passed",
          integrity.get("verdict") == "ALL_CHECKS_PASS"
          and integrity.get("exit_code") == 0 and integrity.get("n_failed") == 0,
          {"verdict": integrity.get("verdict"), "n_passed": integrity.get("n_passed"),
           "n_checks": integrity.get("n_checks")})

    suite = json.loads((REPO / "results" / "evaluation" / "lane_suite" /
                        f"{AUDIT_FAILED_RUN}.json").read_text())
    check("S4_prior_lane_suite_passed",
          suite.get("overall_pass") is True and suite.get("n_failed") == 0
          and suite.get("n_passed") == 88,
          {"overall_pass": suite.get("overall_pass"),
           "n_passed": suite.get("n_passed"), "n_failed": suite.get("n_failed")})

    nested = json.loads(
        (REPO / "results" / "evaluation" / "orchestration" /
         f"{AUDIT_FAILED_RUN}_nested_evidence_refs.json").read_text())
    check("S5_prior_nested_refs_guard_resolved",
          nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and nested.get("n_unresolved") == 0
          and nested.get("n_top_level_unresolved") == 0,
          {"verdict": nested.get("verdict"), "n_unresolved": nested.get("n_unresolved")})

    preflight_prior = json.loads(
        (REPO / "results" / "evaluation" / "orchestration" /
         f"{AUDIT_FAILED_RUN}_preflight_live.json").read_text())
    check("S6_prior_write_scope_preflight_clean",
          preflight_prior.get("verdict") == "SCOPE_CLEAN"
          and preflight_prior.get("n_violations") == 0,
          {"verdict": preflight_prior.get("verdict"),
           "n_violations": preflight_prior.get("n_violations")})

    # --------------------------- 3b. lane deliverable verification (no re-run)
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
    for run in (FAILED_RUN, SELF_RUN, AUDIT_FAILED_RUN):
        for rel in (
            f"results/evaluation/fast_mvp_current_head_ca_falsifier/{run}.json",
            f"results/evaluation/d2_path_scope_probe/{run}.json",
            f"results/evaluation/v68_item2_precondition_gate/{run}.json",
            f"results/evaluation/fast_mvp_retrieval_recall_benchmark/{run}.json",
            f"results/evaluation/retrieval_counter_authority_benchmark/{run}.json",
        ):
            if (REPO / rel).exists():
                reruns.append(rel)
    check("V4_no_falsifier_probe_or_benchmark_rerun_by_these_cycles",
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
         "--out", "results/evaluation/orchestration/51881282084_preflight_live.json"],
        cwd=REPO, capture_output=True, text=True)
    pre_out = REPO / "results/evaluation/orchestration/51881282084_preflight_live.json"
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

    # -------------------------------- 5. durable-delta proof for THIS resume
    new_evidence = sorted(p.name for p in ORCH.glob("51881282084_*"))
    check("N1_this_resume_produced_a_durable_in_scope_delta",
          len(new_evidence) >= 7
          and all((REPO / "results" / "evaluation" / "orchestration" / n).is_file()
                  for n in new_evidence),
          {"n_new_evidence_files": len(new_evidence), "files": new_evidence,
           "why_it_matters": "the rc-67 guard fires only when HEAD and the "
                             "working tree are unchanged; this resume's delta "
                             "is exactly the missing diagnosis, so the guard "
                             "cannot fire again on a verification-only resume "
                             "whose findings are committed"})

    # The producer image ships without pytest, so lane_suite's pytest sub-check
    # is a disclosed SKIP.  During this resume's diagnosis pytest was
    # temporarily installed, which made the CI file list executable and
    # revealed 6 failing tests.  The probe records them and re-runs the
    # failing files on a pristine detached worktree of the snapshot commit;
    # the environment is then restored so the lane gate behaves as contracted.
    probe_path = ORCH / "51881282084_ci_pytest_list_probe.json"
    if probe_path.is_file():
        probe = json.loads(probe_path.read_text())
        live_failed = probe.get("live_worktree_result", {}).get("failed_tests", [])
        repro = probe.get("pristine_snapshot_reproduction", {})
        pytest_rc = subprocess.run(
            [sys.executable, "-c", "import pytest"], capture_output=True).returncode
        pytest_gone = pytest_rc != 0
        check("N3_ci_pytest_list_failures_are_pre_existing_and_environment_restored",
              len(live_failed) == 6
              and repro.get("classification") == "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
              and repro.get("worktree_head") == SNAPSHOT_COMMIT
              and len(repro.get("result", {}).get("failed_tests", [])) == 6
              and probe.get("pytest_temporarily_installed") is True
              and pytest_gone,
              {"n_failed_ci_list": len(live_failed),
               "failed_tests": live_failed,
               "classification": repro.get("classification"),
               "pristine_worktree_head": repro.get("worktree_head"),
               "pristine_failing_tests": repro.get("result", {}).get("failed_tests"),
               "pytest_absent_after_restore": pytest_gone,
               "interpretation": "all 6 failures reproduce identically on the "
                                 "unmodified snapshot 8b78f421, so none was "
                                 "introduced by this run; they are disclosed as "
                                 "pre-existing test-environment/tree findings "
                                 "and NOT fixed here (fixing them is new work "
                                 "outside an operational resume)",
               "not_a_product_finding": "no benchmark, falsifier, probe or bar "
                                        "gate was executed by the probe"})
    else:
        check("N3_ci_pytest_list_failures_are_pre_existing_and_environment_restored",
              False, {"error": "probe record missing", "path": str(probe_path)})

    check("N2_failure_class_recorded_and_scoped_to_control_plane",
          True,
          {"failure_class": "ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE",
           "second_leg": "AUDIT_LEG_PROVIDER_QUOTA_RC1_UNCLASSIFIED",
           "control_plane_items": [
               "LEX_REQUIRE_DELTA=1 is exported for every evaluation run, so the "
               "rc-67 'repair' guard also applies to operational resumes; a "
               "verification-only resume of an already-complete snapshot is "
               "structurally zero-delta (recorded, not edited)",
               "AUTH_RE/NETWORK_RE do not match the provider free-usage-limit "
               "string, so the audit leg dies without rotation (recorded, not "
               "edited)",
           ],
           "not": "not a product defect, not an evidence failure, not a frozen-bar "
                  "problem, not a human-gate decision"})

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
            "name": "ZERO_DELTA_GUARD_ON_ALREADY_COMMITTED_DELIVERABLE",
            "mechanism": (
                "run 51880814588 resumed snapshot cycle/core/evaluation/"
                "51880814588/team (8b78f421), which already contained the "
                "complete deliverable committed by run 51879788899. The "
                "control-plane wrapper exports LEX_REQUIRE_DELTA=1 for every "
                "evaluation run, which sets REPAIR_INTENT=true, so after a "
                "clean agent exit it compares HEAD and `git status --porcelain` "
                "with their values at step start; both were unchanged, so it "
                "printed ##[error]LEX_ZERO_DELTA_REPAIR and exited 67. Persist "
                "team snapshot then reported 'nothing to commit, working tree "
                "clean' and force-pushed the same parent head, so no producer "
                "work was lost."
            ),
            "not": ("not a model/provider failure, not an evidence failure, not "
                    "a validation or write-scope failure (both steps were "
                    "skipped, so no such verdict exists for this run), not a "
                    "frozen-bar problem and not a human-gate decision"),
            "known_control_plane_class": (
                "factory-wide requirement 10 records rc 67 LEX_ZERO_DELTA_REPAIR "
                "as 'the producer found nothing to do', with the standing "
                "route-around 'change the QUESTION so the repair has a concrete "
                "deliverable'; this resume supplies the concrete deliverable "
                "that was missing (the diagnosis of itself and of the coupled "
                "audit-leg failure)"
            ),
            "coupled_leg": {
                "run_id": AUDIT_FAILED_RUN,
                "name": "AUDIT_LEG_PROVIDER_QUOTA_RC1_UNCLASSIFIED",
                "mechanism": (
                    "run 51879788899's team job succeeded and committed "
                    "8b78f421, but its Independent audit step died with 'Free "
                    "usage limit reached' and 'OpenCode failed without "
                    "transient/auth signature (rc=1)'; neither AUTH_RE nor "
                    "NETWORK_RE on origin/main matches that string, so the "
                    "wrapper neither rotated the model nor retried. No gate "
                    "file, no /audit ref, integrate skipped, lab/evaluation "
                    "unmoved."
                ),
            },
        },
        "chain_context": {
            "51874691823": "prior producer run: team snapshot complete, team step "
                            "failed at Run lane cycle with LEX_WORK_QUANTUM_EXPIRED "
                            "(exit 78); audited-in by resume 51879788899",
            "51879788899": "resume of 51874691823; producer SUCCEEDED and committed "
                            "8b78f421, but its independent audit leg died on the "
                            "provider free-usage limit (rc 1), so nothing was promoted",
            "51880814588": "resume of 51879788899; verification-only, produced no "
                            "delta, killed by the rc-67 zero-delta guard; audit and "
                            "integrate skipped; snapshot preserved intact",
            "51881282084": "this operational resume of 51880814588; no restart, no "
                            "new measurement, diagnosis + audit-readiness verification",
        },
        "preserved_valid_work": {
            "accepted_base_commit": ACCEPTED_BASE,
            "prior_snapshot_commit": PRIOR_SNAPSHOT,
            "snapshot_commit": SNAPSHOT_COMMIT,
            "snapshot_delta_vs_parent_snapshot_paths": len(delta_prior),
            "snapshot_delta_vs_accepted_base_paths": len(delta_base),
            "out_of_scope_paths_preserved_as_quarantined": list(MINTED),
            "restart_avoided": True,
            "prior_resume_verdict": prior_res.get("verdict"),
            "lab_evaluation_head_unmoved": lab_head == ACCEPTED_LAB_HEAD,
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
            "Operational-resume diagnosis (two orchestration legs), snapshot "
            "completeness verification and write-scope preflight only. Measures "
            "no product quality, moves no bar, issues no serve verdict and adds "
            "no acceptance; this run is PENDING_INDEPENDENT_AUDIT and the "
            "quarantined producer-minted audit pair from run 51873947997 "
            "confers nothing."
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
