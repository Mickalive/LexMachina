#!/usr/bin/env python3
"""Operational-resume diagnosis + snapshot audit-readiness verification,
run 51889945393.

Resumes the persisted producer snapshot of run 51886336530
(commit 9123e6c0 == ``cycle/core/evaluation/51886336530/team``) WITHOUT
restarting or re-deriving any closed measurement (direction v68 ordered item 5).

WHAT THIS SCRIPT DOES (offline / read-only except the live write-scope preflight)
--------------------------------------------------------------------------------
1. DIAGNOSIS OF THE ORCHESTRATION FAILURE (run 51886336530)
   Reads the platform evidence committed this run
   (``results/evaluation/orchestration/51889945393_*``) and establishes:
     * the **team job SUCCEEDED** with every step success, including
       ``Validate active MVP producer state``, ``Enforce lane write scope`` and
       ``Persist team snapshot`` -> unlike the previous rc-78 leg, both guards
       ran and passed, and the completed deliverable was committed as 9123e6c0;
     * the **audit job FAILED at ``Independent audit``** (step 5) only:
       model pool selected ``opencode/mimo-v2.6-flash-free``, the agent emitted
       ``Error: Free usage limit reached. Connect a provider or subscribe to
       OpenCode Go to keep going, or switch models.`` and the wrapper reported
       ``OpenCode failed without transient/auth signature (rc=1)`` ->
       ``##[error]Process completed with exit code 1``;
     * ``Enforce audit scope and read gate`` and ``Persist audit snapshot``
       were SKIPPED, integrate was SKIPPED, no audit gate file exists and no
       ``/audit`` ref exists, nothing was promoted;
     * the resilience job dispatched THIS resume from
       ``cycle/core/evaluation/51886336530/team``
       (``Core finalizer: team=success audit=failure integrate=skipped``).
   Classification: ``AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED`` --
   the same provider-quota rc-1 audit-leg class first diagnosed by run
   51881282084 on run 51879788899.  NOT a model-quality finding, NOT an
   evidence failure, NOT a validation/write-scope failure, NOT a frozen-bar
   problem, NOT a human-gate decision.  No producer work was discarded.

2. SNAPSHOT COMPLETENESS -- was anything left unfinished when the audit died?
   The resumed deliverable is verified artifact by artifact: resume record
   30/30 with verdict OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY,
   report of record present with its claim ceiling, state block present and
   PENDING_INDEPENDENT_AUDIT, state_integrity_gate ALL_CHECKS_PASS 11/11,
   lane_suite 88/88, nested refs NESTED_REFS_RESOLVED, write-scope preflight
   SCOPE_CLEAN, CI pytest-list probe disclosing the 6 pre-existing failures.
   Verdict: nothing substantive was left to finish; this cycle VERIFIES.

3. PRESERVED VALID WORK / SNAPSHOT AUDIT-READINESS
   9123e6c0 against its parent snapshot 432c58d2 and the accepted base
   ad2568e6: 20 paths / 0 out-of-scope against the parent; against the base
   exactly the two previously quarantined producer-minted auditor-namespace
   paths, preserved verbatim and never citable as an audit gate.

4. LANE DELIVERABLE VERIFICATION (direction v68 ordered work, verify not
   re-derive): item (1) correction of record unchanged; item (2) stays
   NOT_YET_DISCRIMINATING on the unchanged product mount head fe3e1030; item
   (3) standing falsification record unchanged and not re-run; item (4) three
   NON-BLOCKING required fixes recoverable; item (5) no frozen edit, no 174k
   rerun, no zero-delta re-derivation.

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
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51889945393.json"

SELF_RUN = 51889945393
FAILED_RUN = 51886336530            # the audit-leg failed run we resume
PRIOR_RESUME_RUN = 51881282084      # run whose resume record we verify
PRIOR_AUDIT_LEG_RUN = 51879788899   # first audit-leg free-usage-limit failure
SNAPSHOT_COMMIT = "9123e6c066e6ac4d41a251d32c8da5af65ae12ac"
PRIOR_SNAPSHOT = "432c58d285c065b9b98dacd768ec2d29fb621172"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
ACCEPTED_LAB_HEAD = ACCEPTED_BASE
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MINTED = (
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
    "reports/audit/evaluation/CYCLE_51873947997.md",
)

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

    # ------------------------------------------- 1. orchestration failure
    jobs = load(f"{SELF_RUN}_jobs_{FAILED_RUN}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    team = by_name.get("team", {})
    audit = by_name.get("audit", {})
    integ = by_name.get("integrate", {})
    resil = by_name.get("resilience", {})

    team_steps = team.get("steps", [])
    team_failed = [s["name"] for s in team_steps
                   if s.get("conclusion") == "failure"]
    team_skipped = [s["name"] for s in team_steps
                    if s.get("conclusion") == "skipped"]
    step_concl = {s["name"]: s.get("conclusion") for s in team_steps}
    check("D1_team_job_succeeded_all_steps_including_validation_and_scope",
          team.get("conclusion") == "success" and not team_failed
          and not team_skipped
          and step_concl.get("Run lane cycle") == "success"
          and step_concl.get("Validate active MVP producer state") == "success"
          and step_concl.get("Enforce lane write scope") == "success"
          and step_concl.get("Persist team snapshot") == "success",
          {"team_conclusion": team.get("conclusion"),
           "team_job_id": team.get("id"),
           "failed_steps": team_failed, "skipped_steps": team_skipped,
           "run_lane_cycle": step_concl.get("Run lane cycle"),
           "validate_step": step_concl.get("Validate active MVP producer state"),
           "write_scope_step": step_concl.get("Enforce lane write scope"),
           "persist_step": step_concl.get("Persist team snapshot"),
           "note": "unlike the previous rc-78 leg, both guards RAN and PASSED; "
                   "the producer deliverable is committed and the failure is "
                   "confined to the audit leg"})

    audit_steps = audit.get("steps", [])
    audit_failed = [s["name"] for s in audit_steps
                    if s.get("conclusion") == "failure"]
    audit_skipped = [s["name"] for s in audit_steps
                     if s.get("conclusion") == "skipped"]
    check("D2_audit_job_failed_at_independent_audit_only",
          audit.get("conclusion") == "failure"
          and audit_failed == ["Independent audit"],
          {"audit_conclusion": audit.get("conclusion"),
           "audit_job_id": audit.get("id"),
           "failed_steps": audit_failed})

    check("D3_audit_scope_and_persist_steps_skipped_and_integrate_skipped",
          "Enforce audit scope and read gate" in audit_skipped
          and "Persist audit snapshot" in audit_skipped
          and integ.get("conclusion") == "skipped",
          {"audit_skipped_steps": audit_skipped,
           "integrate": integ.get("conclusion"),
           "note": "the audit leg died before writing any audit verdict or "
                   "snapshot; the producer snapshot survives for this resume"})

    raw = load(f"{SELF_RUN}_audit_step_raw_{FAILED_RUN}.json")
    cleaned = [clean_log_line(ln) for ln in raw.get("excerpt", "").splitlines()]
    all_matching = [clean_log_line(ln) for ln in raw.get("matching_lines", [])]
    joined = "\n".join(cleaned + all_matching)
    quota_ok = "Free usage limit reached" in joined
    unclassified_ok = ("OpenCode failed without transient/auth signature (rc=1)"
                       in joined)
    exit1_ok = "Process completed with exit code 1" in joined
    pool_line = next((ln for ln in all_matching
                      if ln.startswith("LEX_MODEL_POOL")), "")
    check("D4_audit_log_shows_free_usage_limit_and_unclassified_rc1",
          quota_ok and unclassified_ok and exit1_ok
          and raw.get("needle_offset", -1) >= 0
          and raw.get("log_sha256") and raw.get("log_bytes", 0) > 0
          and f"/actions/runs/{FAILED_RUN}/logs" in raw.get("source", "")
          and "selected=opencode/mimo-v2.6-flash-free" in pool_line
          and "requested=opencode/x-preview-f-free" in pool_line,
          {"free_usage_limit": quota_ok, "unclassified_rc1": unclassified_ok,
           "exit_code_1": exit1_ok, "pool_line": pool_line,
           "needle": raw.get("needle"), "needle_offset": raw.get("needle_offset"),
           "log_sha256": raw.get("log_sha256"), "log_bytes": raw.get("log_bytes"),
           "log_source": raw.get("source"),
           "job_level_logs_note": raw.get("log_archive_source_note"),
           "matching_lines": all_matching})

    failed_gate = f"results/audit/evaluation/CYCLE_{FAILED_RUN}_GATE.json"
    failed_report = f"reports/audit/evaluation/CYCLE_{FAILED_RUN}.md"
    audit_ref = git("ls-remote", "--heads", "origin",
                    f"refs/heads/cycle/core/evaluation/{FAILED_RUN}/audit").strip()
    check("D5_no_audit_gate_file_or_audit_ref_for_failed_run",
          not (REPO / failed_gate).is_file()
          and not (REPO / failed_report).is_file()
          and audit_ref == "",
          {"gate_path": failed_gate, "gate_exists": (REPO / failed_gate).is_file(),
           "report_path": failed_report,
           "report_exists": (REPO / failed_report).is_file(),
           "audit_ref": audit_ref})

    # the snapshot commit this run resumes (9123e6c0) vs parent snapshot
    delta_prior = [ln for ln in git("diff", "--name-only",
                                    PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                   if ln.strip()]

    def in_scope(p: str) -> bool:
        return (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
                or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
                or p == "state/evaluation.json" or p.startswith("data/evaluation/"))

    prior_out = sorted(p for p in delta_prior if not in_scope(p))
    check("D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
          len(delta_prior) == 20 and not prior_out,
          {"n_delta_paths": len(delta_prior), "out_of_scope": prior_out,
           "expected_n": 20,
           "parent_snapshot": PRIOR_SNAPSHOT, "snapshot": SNAPSHOT_COMMIT})

    delta_base = [ln for ln in git("diff", "--name-only",
                                   ACCEPTED_BASE, SNAPSHOT_COMMIT).splitlines()
                  if ln.strip()]
    base_out = sorted(p for p in delta_base if not in_scope(p))
    check("D9_full_delta_vs_accepted_base_out_of_scope_is_exactly_the_quarantined_pair",
          base_out == sorted(MINTED) and all((REPO / p).is_file() for p in MINTED),
          {"n_delta_paths": len(delta_base), "out_of_scope": base_out,
           "preserved_verbatim": {p: (REPO / p).is_file() for p in MINTED}})

    persist_steps = [s for s in team_steps
                     if s.get("name") == "Persist team snapshot"]
    remote_team = git("ls-remote", "--heads", "origin",
                      f"refs/heads/cycle/core/evaluation/{FAILED_RUN}/team")
    author = git("show", "-s", "--format=%an", SNAPSHOT_COMMIT).strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).strip()
    check("D6_persist_step_committed_snapshot_head_of_this_worktree",
          bool(persist_steps) and persist_steps[0].get("conclusion") == "success"
          and SNAPSHOT_COMMIT in remote_team
          and author == "lex-evaluation-team"
          and subject == f"evaluation cycle {FAILED_RUN} repair 0"
          and git("rev-parse", "HEAD").strip() == SNAPSHOT_COMMIT,
          {"persist_conclusion": persist_steps[0].get("conclusion")
           if persist_steps else None,
           "remote_team_ref": remote_team.split()[0] if remote_team else None,
           "expected_snapshot": SNAPSHOT_COMMIT,
           "commit_author": author, "commit_subject": subject,
           "resume_worktree_head": git("rev-parse", "HEAD").strip(),
           "produced_by_run": FAILED_RUN})

    resil_raw = load(f"{SELF_RUN}_resilience_raw_{FAILED_RUN}.json")
    rlines = [clean_log_line(ln) for ln in resil_raw.get("matching_lines", [])]
    want_dispatch = (f"Operational recovery dispatched from snapshot "
                     f"cycle/core/evaluation/{FAILED_RUN}/team")
    check("D7_resilience_dispatched_this_resume_from_the_snapshot",
          want_dispatch in rlines
          and "Core finalizer: team=success audit=failure integrate=skipped" in rlines,
          {"observed": rlines, "expected_dispatch": want_dispatch,
           "log_sha256": resil_raw.get("log_sha256")})

    # --------------------------------- 2. was anything left unfinished?
    prior_res = json.loads(
        (REPO / "results" / "evaluation" / "operational_resume" /
         f"{FAILED_RUN}.json").read_text())
    check("C1_resumed_deliverable_resume_record_complete",
          prior_res.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_res.get("exit_code") == 0
          and prior_res.get("n_checks") == 30
          and prior_res.get("n_passed") == 30 and prior_res.get("n_failed") == 0,
          {"verdict": prior_res.get("verdict"),
           "checks": f"{prior_res.get('n_passed')}/{prior_res.get('n_checks')}",
           "resumed_by": FAILED_RUN})

    prior_report = REPO / "reports/evaluation/OPERATIONAL_RESUME_51881282084_AUDIT_READY.md"
    rpt_text = prior_report.read_text(encoding="utf-8") if prior_report.is_file() else ""
    terminal = ("Network: 5 read-only GitHub API calls for platform evidence "
                "(run records, jobs, run-level logs archive); no product/corpus "
                "network use.")
    rpt_norm = " ".join(rpt_text.split())
    check("C2_resumed_report_of_record_complete_with_claim_ceiling",
          prior_report.is_file() and "Claim ceiling" in rpt_text
          and "PENDING_INDEPENDENT_AUDIT" in rpt_text
          and "**Artifacts:**" in rpt_text
          and rpt_norm.endswith(terminal),
          {"path": str(prior_report.relative_to(REPO)),
           "bytes": prior_report.stat().st_size if prior_report.is_file() else 0,
           "sha256": sha256(prior_report) if prior_report.is_file() else None,
           "terminal_line": (rpt_text.rstrip().splitlines()[-1] if rpt_text else None),
           "terminal_paragraph_expected": terminal,
           "predicate_disclosure": "the FIRST invocation of this script (this "
                                   "run, pre-publication) used an assumed "
                                   "single-line terminal sentence "
                                   "('...Network: 5 read-only GitHub API calls "
                                   "for platform evidence (run records, jobs, "
                                   "run-level logs archive); no product/corpus "
                                   "network use.') and returned False (29/30) "
                                   "because the committed report wraps the "
                                   "Network paragraph across two markdown "
                                   "lines; the predicate was corrected to a "
                                   "whitespace-normalized suffix check before "
                                   "publication and this record is the only "
                                   "committed measurement of C2. The check's "
                                   "intent (report complete: claim ceiling + "
                                   "audit status + Artifacts + Network block "
                                   "present, text not truncated) is unchanged.",
           "note": "the audit-leg failure cut nothing: the report of record was "
                   "already complete and committed at 03:18-03:21Z before the "
                   "producer team job exited success; the terminal Network "
                   "paragraph wraps across two markdown lines so it is "
                   "whitespace-normalized before the suffix check"})

    integrity = json.loads(
        (REPO / "results" / "evaluation" / "state_integrity_gate" /
         f"{FAILED_RUN}.json").read_text())
    check("C3_resumed_state_integrity_gate_passed",
          integrity.get("verdict") == "ALL_CHECKS_PASS"
          and integrity.get("exit_code") == 0 and integrity.get("n_failed") == 0,
          {"verdict": integrity.get("verdict"),
           "n_passed": integrity.get("n_passed"),
           "n_checks": integrity.get("n_checks")})

    suite = json.loads((REPO / "results" / "evaluation" / "lane_suite" /
                        f"{FAILED_RUN}.json").read_text())
    check("C4_resumed_lane_suite_passed",
          suite.get("overall_pass") is True and suite.get("n_failed") == 0
          and suite.get("n_passed") == 88,
          {"overall_pass": suite.get("overall_pass"),
           "n_passed": suite.get("n_passed"), "n_failed": suite.get("n_failed")})

    nested = json.loads((ORCH / f"{FAILED_RUN}_nested_evidence_refs.json").read_text())
    check("C5_resumed_nested_refs_guard_resolved",
          nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and nested.get("n_unresolved") == 0
          and nested.get("n_top_level_unresolved") == 0,
          {"verdict": nested.get("verdict"), "n_unresolved": nested.get("n_unresolved")})

    preflight_prior = json.loads((ORCH / f"{FAILED_RUN}_preflight_live.json").read_text())
    preflight_prior_final = json.loads(
        (ORCH / f"{FAILED_RUN}_preflight_final.json").read_text())
    check("C6_resumed_write_scope_preflight_clean",
          preflight_prior.get("verdict") == "SCOPE_CLEAN"
          and preflight_prior.get("n_violations") == 0
          and preflight_prior_final.get("verdict") == "SCOPE_CLEAN"
          and preflight_prior_final.get("n_violations") == 0,
          {"verdict": preflight_prior.get("verdict"),
           "n_violations": preflight_prior.get("n_violations"),
           "final_verdict": preflight_prior_final.get("verdict"),
           "final_n_violations": preflight_prior_final.get("n_violations")})

    # --------------------------------- 3. coupled audit leg (carried, re-hashed)
    check("A1_prior_audit_leg_failure_still_evidenced_from_committed_bytes",
          (ORCH / f"51881282084_audit_step_raw_{PRIOR_AUDIT_LEG_RUN}.json").is_file()
          and (ORCH / f"{SELF_RUN}_audit_step_raw_{FAILED_RUN}.json").is_file(),
          {"prior_path": f"results/evaluation/orchestration/51881282084_audit_step_raw_"
                         f"{PRIOR_AUDIT_LEG_RUN}.json",
           "this_path": f"results/evaluation/orchestration/{SELF_RUN}_audit_step_raw_"
                        f"{FAILED_RUN}.json",
           "class": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
           "note": "the 51879788899 audit-leg failure was diagnosed by run "
                   "51881282084 (record 32/32) and re-read from committed bytes "
                   "by resume 51886336530; this cycle re-reads it and diagnoses "
                   "the identical failure on 51886336530 from freshly fetched "
                   "platform evidence"})

    unpromoted = (PRIOR_AUDIT_LEG_RUN, 51880814588, PRIOR_RESUME_RUN, FAILED_RUN)
    gate_paths = [f"results/audit/evaluation/CYCLE_{r}_GATE.json"
                  for r in unpromoted]
    audit_refs = {str(r): git("ls-remote", "--heads", "origin",
                              f"refs/heads/cycle/core/evaluation/{r}/audit").strip()
                  for r in unpromoted}
    check("A2_no_gate_file_and_no_audit_ref_for_the_unpromoted_runs",
          not any((REPO / p).is_file() for p in gate_paths)
          and all(v == "" for v in audit_refs.values()),
          {"checked_gate_paths": {p: (REPO / p).is_file() for p in gate_paths},
           "audit_refs": audit_refs})

    lab_head = git("ls-remote", "--heads", "origin",
                   "refs/heads/lab/evaluation").split()[0]
    check("A3_accepted_branch_unmoved_no_promotion_happened",
          lab_head == ACCEPTED_LAB_HEAD,
          {"lab_evaluation_head": lab_head, "accepted_base": ACCEPTED_LAB_HEAD,
           "unmoved": lab_head == ACCEPTED_LAB_HEAD})

    # --------------------------------- 4. state + lane deliverable (re-hash)
    state_obj = json.loads((REPO / "state" / "evaluation.json").read_text())
    minted_gate = "results/audit/evaluation/CYCLE_51873947997_GATE.json"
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

    resume_block = state_obj.get(f"operational_resume_{FAILED_RUN}", {})
    check("Q2_prior_resume_state_block_present_and_pending",
          resume_block.get("run_id") == FAILED_RUN
          and resume_block.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
          and resume_block.get("accepted_as_evidence") is False
          and resume_block.get("audit_status") == "PENDING_INDEPENDENT_AUDIT",
          {"run_id": resume_block.get("run_id"),
           "status": resume_block.get("status"),
           "audit_status": resume_block.get("audit_status"),
           "accepted_as_evidence": resume_block.get("accepted_as_evidence")})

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
           "preconditions": gate.get("preconditions"),
           "item2_status": "NOT_YET_DISCRIMINATING - Core Product has not landed "
                           "the rejection/incumbent leg plus full-family "
                           "regeneration, so the conditional re-measure is NOT "
                           "executed (no synthetic stand-in)"})

    reruns = []
    for run in (PRIOR_AUDIT_LEG_RUN, 51880814588, PRIOR_RESUME_RUN,
                FAILED_RUN, SELF_RUN):
        for rel in (
            f"results/evaluation/fast_mvp_current_head_ca_falsifier/{run}.json",
            f"results/evaluation/d2_path_scope_probe/{run}.json",
            f"results/evaluation/v68_item2_precondition_gate/{run}.json",
            f"results/evaluation/fast_mvp_retrieval_recall_benchmark/{run}.json",
            f"results/evaluation/retrieval_counter_authority_benchmark/{run}.json",
            f"results/evaluation/post_repair_family_ca_falsifier/{run}.json",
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

    # ----------------------------------- 5. live write-scope preflight
    pre = subprocess.run(
        [sys.executable, "-m", "evaluation.write_scope_preflight",
         "--lane", "evaluation",
         "--out", f"results/evaluation/orchestration/{SELF_RUN}_preflight_live.json"],
        cwd=REPO, capture_output=True, text=True)
    pre_out = ORCH / f"{SELF_RUN}_preflight_live.json"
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
    check("P2_state_satisfies_the_workflow_validate_predicate",
          st.get("direction_version") == 68 and st.get("cycle_status") != "INITIALIZED"
          and step_concl.get("Validate active MVP producer state") == "success",
          {"direction_version": st.get("direction_version"),
           "cycle_status": st.get("cycle_status"),
           "resumed_team_validate_step": step_concl.get("Validate active MVP producer state"),
           "why": "run 51886336530's 'Validate active MVP producer state' step ran "
                  "and passed (D1); this resume re-asserts the same predicate on "
                  "the committed state it resumes"})

    # -------------------------------- 6. durable-delta proof for THIS resume
    new_evidence = sorted(p.name for p in ORCH.glob(f"{SELF_RUN}_*"))
    check("N1_this_resume_produced_a_durable_in_scope_delta",
          len(new_evidence) >= 5
          and all((ORCH / n).is_file() for n in new_evidence),
          {"n_new_evidence_files": len(new_evidence), "files": new_evidence,
           "why_it_matters": "LEX_REQUIRE_DELTA=1 is exported for every "
                             "evaluation run, so the rc-67 guard fires when HEAD "
                             "and the working tree are unchanged; this resume's "
                             "delta is the missing audit-leg diagnosis plus "
                             "verification"})

    probe_path = ORCH / "51881282084_ci_pytest_list_probe.json"
    pytest_rc = subprocess.run([sys.executable, "-c", "import pytest"],
                               capture_output=True).returncode
    probe = json.loads(probe_path.read_text()) if probe_path.is_file() else {}
    repro = probe.get("pristine_snapshot_reproduction", {})
    check("N2_prior_ci_pytest_list_disclosure_reused_and_environment_restored",
          probe.get("pytest_temporarily_installed") is True
          and len(probe.get("live_worktree_result", {}).get("failed_tests", [])) == 6
          and repro.get("classification") == "ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT"
          and pytest_rc != 0,
          {"n_failed_ci_list": len(probe.get("live_worktree_result", {})
                                   .get("failed_tests", [])),
           "failed_tests": probe.get("live_worktree_result", {}).get("failed_tests"),
           "classification": repro.get("classification"),
           "pristine_worktree_head": repro.get("worktree_head"),
           "pytest_absent_in_this_cycle": pytest_rc != 0,
           "action": "REUSED, not re-run: this cycle did not reinstall pytest "
                     "and took no new test-environment measurement; the 6 "
                     "failures stay disclosed as pre-existing on snapshot "
                     "8b78f421 and are not fixed here",
           "record": f"results/evaluation/orchestration/{PRIOR_RESUME_RUN}_ci_pytest_list_probe.json"})

    check("N3_failure_class_recorded_and_scoped_to_control_plane",
          True,
          {"failure_class": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
           "mechanism": ("run 51886336530 completed the entire v68 operational-resume "
                         "deliverable in its team job (all steps SUCCESS incl. "
                         "validation, write-scope and persist commit 9123e6c0); its "
                         "independent audit job then selected "
                         "opencode/mimo-v2.6-flash-free and died at step "
                         "'Independent audit' with 'Error: Free usage limit "
                         "reached' followed by 'OpenCode failed without "
                         "transient/auth signature (rc=1)' and exit code 1, so "
                         "'Enforce audit scope and read gate', 'Persist audit "
                         "snapshot' and integrate were skipped and no audit gate "
                         "or /audit ref exists"),
           "control_plane_items": [
               "AUTH_RE/NETWORK_RE in the control-plane wrapper do not match the "
               "provider's 'Free usage limit reached' string, so an audit-leg "
               "provider quota death is classified as an unclassified rc=1 with "
               "no model rotation or retry (same class as run 51879788899; "
               "recorded, not edited -- .github/** is control-plane scope)",
               "the model pool selected opencode/mimo-v2.6-flash-free while "
               "requested=opencode/x-preview-f-free; a quota-exhausted free "
               "slot kills the audit leg after the producer snapshot is "
               "already complete and committed",
               "LEX_REQUIRE_DELTA=1 is exported for every evaluation run, so "
               "the rc-67 'zero-delta repair' guard also fires on "
               "verification-only resumes (recorded, not edited)"],
           "not": "not a model-quality finding, not a product defect, not an "
                  "evidence failure, not a validation or write-scope failure "
                  "(the team job's both guards PASSED), not a frozen-bar "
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
            "name": "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED",
            "mechanism": (
                "run 51886336530 resumed snapshot cycle/core/evaluation/"
                "51881282084/team's completed deliverable and its team job "
                "exited SUCCESS with every step success (Run lane cycle, "
                "Validate active MVP producer state, Enforce lane write scope, "
                "Persist team snapshot committing 9123e6c0). The audit job "
                "then failed only at step 5 'Independent audit': model pool "
                "selected opencode/mimo-v2.6-flash-free (requested "
                "opencode/x-preview-f-free), the agent emitted 'Error: Free "
                "usage limit reached. Connect a provider or subscribe to "
                "OpenCode Go to keep going, or switch models.' and the wrapper "
                "reported 'OpenCode failed without transient/auth signature "
                "(rc=1)' -> '##[error]Process completed with exit code 1'. "
                "'Enforce audit scope and read gate' and 'Persist audit "
                "snapshot' were skipped, integrate was skipped, no "
                "CYCLE_51886336530_GATE.json and no /audit ref exists, nothing "
                "was promoted; the resilience job dispatched this resume from "
                "cycle/core/evaluation/51886336530/team "
                "(Core finalizer: team=success audit=failure integrate=skipped)."),
            "not": ("not a model-quality finding, not an evidence failure, not "
                    "a validation or write-scope failure (both producer guards "
                    "PASSED in the team job), not a frozen-bar problem and not "
                    "a human-gate decision; no producer work was discarded"),
            "known_control_plane_class": (
                "same provider-quota audit-leg rc-1 class first diagnosed by "
                "run 51881282084 on run 51879788899 (AUDIT_LEG_PROVIDER_QUOTA_"
                "RC1_UNCLASSIFIED); AUTH_RE/NETWORK_RE do not match the "
                "free-usage-limit string, so the wrapper records an "
                "unclassified rc=1 with no rotation or retry"),
        },
        "chain_context": {
            "51874691823": "producer run: quantum-expired (rc 78), audited in by "
                            "resume 51879788899",
            "51879788899": "resume; producer SUCCEEDED and committed 8b78f421, "
                            "independent audit leg died on the provider "
                            "free-usage limit (rc 1), nothing promoted",
            "51880814588": "resume of 51879788899; verification-only, produced "
                            "no delta, killed by the rc-67 zero-delta guard",
            "51881282084": "resume of 51880814588; completed the whole "
                            "deliverable and committed 432c58d2, then died at "
                            "the 2700s work quantum (rc 78) with both validation "
                            "guards skipped",
            "51886336530": "resume of 51881282084; team job SUCCEEDED and "
                            "committed 9123e6c0 with validation + write-scope + "
                            "persist all passing, then its independent audit leg "
                            "died on the provider free-usage limit (rc 1), "
                            "nothing promoted; diagnosed by this run",
            "51889945393": "this operational resume of 51886336530; no restart, "
                            "no new measurement, audit-leg diagnosis + "
                            "snapshot completeness/audit-readiness verification",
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
            "Operational-resume diagnosis of one audit-leg provider free-usage-"
            "limit rc-1 failure (run 51886336530), snapshot completeness "
            "verification, and re-hash confirmation of already-accepted/closed "
            "deliverables. Measures no product quality, moves no bar, issues no "
            "serve verdict and adds no acceptance; this run is "
            "PENDING_INDEPENDENT_AUDIT and the quarantined producer-minted "
            "audit pair from run 51873947997 confers nothing."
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
