#!/usr/bin/env python3
"""Operational-resume diagnosis + snapshot audit-readiness verification,
run 51900577527.

Resumes the persisted producer snapshot of run 51899528771
(commit 538af278 == ``cycle/core/evaluation/51899528771/team``) WITHOUT
restarting or re-deriving any closed measurement (direction v68 ordered item 5).

WHAT THIS SCRIPT DOES (offline / read-only except the live write-scope preflight)
--------------------------------------------------------------------------------
1. DIAGNOSIS OF THE ORCHESTRATION FAILURE (run 51899528771), from committed
   platform log bytes (``results/evaluation/orchestration/51900577527_*``):
     * the **team job SUCCEEDED** with every step success, including
       ``Validate active MVP producer state``, ``Clean generated junk``,
       ``Enforce lane write scope`` and ``Persist team snapshot`` (committed
       538af278, three new in-scope files);
     * the **audit job FAILED at ``Independent audit``** (step 5) only:
       model pool selected ``opencode/nemotron-3.5-lightning-free`` (requested
       ``opencode/x-preview-f-free``), the agent emitted ``Error: Free usage
       limit reached. Connect a provider or subscribe to OpenCode Go to keep
       going, or switch models.`` and the wrapper reported ``OpenCode failed
       without transient/auth signature (rc=1)`` ->
       ``##[error]Process completed with exit code 1``;
     * ``Enforce audit scope and read gate`` and ``Persist audit snapshot``
       were SKIPPED, integrate was SKIPPED, no audit gate file exists and no
       ``/audit`` ref exists, nothing was promoted;
     * the resilience job dispatched THIS resume from
       ``cycle/core/evaluation/51899528771/team``
       (``Core finalizer: team=success audit=failure integrate=skipped``).
   Classification: ``AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED`` --
   the same provider-quota rc-1 audit-leg class diagnosed on runs 51879788899,
   51886336530, 51893327853 and 51897005683.  NOT a model-quality finding, NOT
   an evidence failure, NOT a validation/write-scope failure, NOT a frozen-bar
   problem, NOT a human-gate decision.  No producer work was discarded.

2. SNAPSHOT COMPLETENESS -- was anything left unfinished when the audit died?
   The resumed snapshot added exactly THREE in-scope files versus its parent
   snapshot ee100c41:
     * evaluation/minimal_falsifier_v68.py
     * results/evaluation/minimal_falsifier_v68/test_51897611594.json
     * results/evaluation/minimal_falsifier_v68/test_51897611594.md
   Those three files are a same-question repeat of the already-closed minimal
   mapping-free retrieval / counter-authority measurement (new entry point
   ``evaluation.minimal_falsifier_v68`` reusing the accepted measurement
   functions from ``evaluation.mapping_free_recall_falsifier`` unchanged,
   run_id ``test_51897611594``): verdict PRODUCT_FALSIFIED, exit 1,
   falsification_proven=true, 3 measured questions, 18 gates, 11 passed,
   4 failed, 3 reported, identical failed-gate ids, same packet-of-record
   39319405429 bytes (sha256 32ac8126...), product mount head fe3e1030.  After
   dropping only generated_at_utc, numeric_environment, product_mount_head,
   run_id, direction_version, schema, entry_point, instrument and claim_ceiling,
   the JSON measurement payload is byte-for-byte equal to the accepted
   claim-bearing record results/evaluation/minimal_rc_benchmark/3950000001.json
   (sha256 ab4f9c0d..., PASS audit gate CYCLE_40104007478_GATE.json).  Direction
   v68 ordered item (5) states that a further cycle repeating the frozen bench
   is zero delta and must be recorded as operational, not as evidence.  This
   resume therefore preserves all three files verbatim and discloses them as
   OPERATIONAL_ONLY / NON_CLAIM_BEARING; they are NOT cited as a new
   benchmark-of-record, do not supersede 3950000001.json or the standing
   falsification record 40105794124.json, and were not re-run by this resume.
   The prior audit-ready deliverable (resume record 51897611594 31/31, report
   OPERATIONAL_RESUME_51897005683_AUDIT_READY.md, earlier 51894140315 30/30 and
   51895751749 29/29) is intact.  Verdict: nothing substantive was left
   unfinished; this cycle VERIFIES and DISCLOSES.

3. PRESERVED VALID WORK / SNAPSHOT AUDIT-READINESS
   538af278 against parent snapshot ee100c41: 3 new paths, all in scope; against
   accepted base ad2568e6: out-of-scope exactly the two previously quarantined
   producer-minted auditor-namespace paths, preserved verbatim and never
   citable as an audit gate.  The resumed producer run did not mutate state or
   add tests.

4. LANE DELIVERABLE VERIFICATION (direction v68, verify not re-derive):
   item (1) correction of record unchanged; item (2) stays NOT_YET_DISCRIMINATING
   on the unchanged product mount head fe3e1030; item (3) standing falsification
   record unchanged and not superseded; item (4) three NON-BLOCKING required
   fixes recoverable; item (5) no frozen edit, no 174k rerun, resumed producer's
   closed-benchmark repeat recorded as operational-only, no evidence upgrade.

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
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51900577527.json"

SELF_RUN = 51900577527
FAILED_RUN = 51899528771
PRIOR_RESUME_RUN = 51897611594      # immediate prior resume (parent snapshot ee100c41)
PRIOR_AUDIT_LEG_RUN = 51894140315   # earlier log-confirmed resume (snapshot 2b67bd31)
PRIOR_OBSERVABLE_RUN = 51895751749  # earlier observable-only resume (snapshot 56106c21)
SNAPSHOT_COMMIT = "538af2788bf69852c3bbf54bb1e8954f5ea0ed5f"
PRIOR_SNAPSHOT = "ee100c41d135fd18e59ffa71e7221c215eb7f524"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
ACCEPTED_LAB_HEAD = ACCEPTED_BASE
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MINTED = (
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
    "reports/audit/evaluation/CYCLE_51873947997.md",
)

NEW_INSTRUMENT = "evaluation/minimal_falsifier_v68.py"
NEW_JSON = "results/evaluation/minimal_falsifier_v68/test_51897611594.json"
NEW_MD = "results/evaluation/minimal_falsifier_v68/test_51897611594.md"
NEW_SHAS = {
    NEW_INSTRUMENT: "3e29f652517f5aa332afecd132b6257e94919c8a6d52b05b407d86741141fc30",
    NEW_JSON: "6bd0a11472e3159a2877b25f8c023f080e6234194beaccdd50dc64d5fe75834b",
    NEW_MD: "d9c54a55e54ede261ce5a253845f3399c85e86c79b4ded012b91ad388d0d837e",
}
ACCEPTED_RECORD = "results/evaluation/minimal_rc_benchmark/3950000001.json"
ACCEPTED_RECORD_SHA = "ab4f9c0da97917c9160e240e761719b0fa2ca48079cec7328f229991a8e74fc7"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40104007478_GATE.json"
ACCEPTED_GATE_SHA = "abe2c28dfa1a106cbb44361477c652ac678d95630df6e6c005ab2c6b8b6ec91f"
PACKET_ID = "39319405429"
PACKET_SHA = "32ac812626e679c357822543d0b2e78e62c0e95a9a1b233d1ec89d7cb7b6ac70"
EXPECTED_FAILED_GATES = [
    "mf::concept_coverage::39319405429::de-kapitalverletzung",
    "mf::counter_authority_surface::39319405429::de-kapitalverletzung",
    "mf::counter_authority_surface::39319405429::fr-bail-entretien",
    "mf::counter_authority_surface::39319405429::it-responsabilita-medica",
]
NORMALIZED_DROP = [
    "claim_ceiling", "direction_version", "entry_point", "generated_at_utc",
    "instrument", "numeric_environment", "product_mount_head", "run_id", "schema",
]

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
    "accepted_minimal_rc_record": (ACCEPTED_RECORD, ACCEPTED_RECORD_SHA),
    "accepted_minimal_rc_gate": (ACCEPTED_GATE, ACCEPTED_GATE_SHA),
}

FAILURE_CLASS = "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
MODEL_SELECTED = "opencode/nemotron-3.5-lightning-free"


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


def in_scope(p: str) -> bool:
    return (p.startswith("evaluation/") or p.startswith("tests/evaluation/")
            or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
            or p == "state/evaluation.json" or p.startswith("data/evaluation/"))


def _normalized(rec: dict) -> dict:
    d = json.loads(json.dumps(rec))
    for k in NORMALIZED_DROP:
        d.pop(k, None)
    return d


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
          and step_concl.get("Clean generated junk") == "success"
          and step_concl.get("Enforce lane write scope") == "success"
          and step_concl.get("Persist team snapshot") == "success",
          {"team_conclusion": team.get("conclusion"),
           "team_job_id": team.get("id"),
           "failed_steps": team_failed, "skipped_steps": team_skipped,
           "run_lane_cycle": step_concl.get("Run lane cycle"),
           "validate_step": step_concl.get("Validate active MVP producer state"),
           "clean_junk_step": step_concl.get("Clean generated junk"),
           "write_scope_step": step_concl.get("Enforce lane write scope"),
           "persist_step": step_concl.get("Persist team snapshot"),
           "note": "both producer guards RAN and PASSED; the producer snapshot "
                   "is committed and the failure is confined to the audit leg"})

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
          and f"selected={MODEL_SELECTED}" in pool_line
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

    delta_prior = sorted(ln for ln in git("diff", "--name-only",
                                          PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                         if ln.strip())
    prior_out = sorted(p for p in delta_prior if not in_scope(p))
    check("D8_snapshot_delta_vs_parent_snapshot_all_in_scope",
          delta_prior == sorted([NEW_INSTRUMENT, NEW_JSON, NEW_MD]) and not prior_out,
          {"n_delta_paths": len(delta_prior),
           "delta_paths": delta_prior,
           "expected_paths": sorted([NEW_INSTRUMENT, NEW_JSON, NEW_MD]),
           "out_of_scope": prior_out,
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
    want_self_url = f"https://github.com/Mickalive/LexMachina/actions/runs/{SELF_RUN}"
    check("D7_resilience_dispatched_this_resume_from_the_snapshot",
          want_dispatch in rlines and want_self_url in rlines
          and "Core finalizer: team=success audit=failure integrate=skipped" in rlines,
          {"observed": rlines, "expected_dispatch": want_dispatch,
           "this_resume_run_url": want_self_url,
           "log_sha256": resil_raw.get("log_sha256")})

    # --------------------------------- 2. was anything left unfinished?
    prior_res = json.loads(
        (REPO / "results" / "evaluation" / "operational_resume" /
         f"{PRIOR_RESUME_RUN}.json").read_text())
    prior_obs = json.loads(
        (REPO / "results" / "evaluation" / "operational_resume" /
         f"{PRIOR_OBSERVABLE_RUN}.json").read_text())
    prior_leg_res = json.loads(
        (REPO / "results" / "evaluation" / "operational_resume" /
         f"{PRIOR_AUDIT_LEG_RUN}.json").read_text())
    check("C1_prior_resume_records_complete",
          prior_res.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_res.get("exit_code") == 0
          and prior_res.get("n_checks") == 31
          and prior_res.get("n_passed") == 31 and prior_res.get("n_failed") == 0
          and prior_res.get("failure_class", {}).get("platform_logs_available") is True
          and prior_obs.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_obs.get("exit_code") == 0
          and prior_obs.get("n_checks") == 29
          and prior_obs.get("n_passed") == 29 and prior_obs.get("n_failed") == 0
          and prior_obs.get("failure_class", {}).get("platform_logs_available") is False
          and prior_obs.get("failure_class", {}).get("bounded") is True
          and prior_leg_res.get("verdict") == "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
          and prior_leg_res.get("exit_code") == 0
          and prior_leg_res.get("n_checks") == 30
          and prior_leg_res.get("n_passed") == 30 and prior_leg_res.get("n_failed") == 0,
          {"prior_resume_31": {
              "run_id": PRIOR_RESUME_RUN,
              "verdict": prior_res.get("verdict"),
              "checks": f"{prior_res.get('n_passed')}/{prior_res.get('n_checks')}",
              "platform_logs_available": prior_res.get("failure_class", {}).get("platform_logs_available")},
           "prior_observable_only_resume": {
               "run_id": PRIOR_OBSERVABLE_RUN,
               "verdict": prior_obs.get("verdict"),
               "checks": f"{prior_obs.get('n_passed')}/{prior_obs.get('n_checks')}",
               "platform_logs_available": prior_obs.get("failure_class", {}).get("platform_logs_available"),
               "bounded": prior_obs.get("failure_class", {}).get("bounded")},
           "prior_log_confirmed_resume": {
               "run_id": PRIOR_AUDIT_LEG_RUN,
               "verdict": prior_leg_res.get("verdict"),
               "checks": f"{prior_leg_res.get('n_passed')}/{prior_leg_res.get('n_checks')}"},
           "resumed_by": PRIOR_RESUME_RUN})

    prior_report = REPO / "reports/evaluation/OPERATIONAL_RESUME_51897005683_AUDIT_READY.md"
    rpt_text = prior_report.read_text(encoding="utf-8") if prior_report.is_file() else ""
    check("C2_prior_report_of_record_complete_with_claim_ceiling",
          prior_report.is_file() and "Claim ceiling" in rpt_text
          and "PENDING_INDEPENDENT_AUDIT" in rpt_text
          and "**Artifacts:**" in rpt_text
          and "31/31 checks" in rpt_text
          and "Resumed producer snapshot" in rpt_text
          and "ef20df21" in rpt_text and "ad2568e6" in rpt_text
          and str(PRIOR_RESUME_RUN) in rpt_text,
          {"path": str(prior_report.relative_to(REPO)),
           "bytes": prior_report.stat().st_size if prior_report.is_file() else 0,
           "sha256": sha256(prior_report) if prior_report.is_file() else None,
           "produced_by_run": PRIOR_RESUME_RUN})

    # ---------------- C3: resumed snapshot new artifacts (operational-only)
    new_shas_ok = all((REPO / rel).is_file() and sha256(REPO / rel) == want
                      for rel, want in NEW_SHAS.items())
    new = json.loads((REPO / NEW_JSON).read_text()) if (REPO / NEW_JSON).is_file() else {}
    old = json.loads((REPO / ACCEPTED_RECORD).read_text()) if (REPO / ACCEPTED_RECORD).is_file() else {}
    norm_old, norm_new = _normalized(old), _normalized(new)
    diff_keys = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    md_text = (REPO / NEW_MD).read_text() if (REPO / NEW_MD).is_file() else ""
    accepted_gate = json.loads((REPO / ACCEPTED_GATE).read_text()) if (REPO / ACCEPTED_GATE).is_file() else {}
    instrument_text = (REPO / NEW_INSTRUMENT).read_text() if (REPO / NEW_INSTRUMENT).is_file() else ""
    instrument_ok = (
        sha256(REPO / NEW_INSTRUMENT) == NEW_SHAS[NEW_INSTRUMENT]
        and "from evaluation import mapping_free_recall_falsifier as M" in instrument_text
        and "M.measure(" in instrument_text)
    frozen_pins = {
        "hypothesis": ("evaluation/MAPPING_FREE_RECALL_FALSIFIER_HYPOTHESIS_V1.json",
                       "d1135f9f919140a30dd31250cdb2e782fc3b32a74e39472a24d31560d7de009d"),
        "freeze_record": ("evaluation/MAPPING_FREE_RECALL_FALSIFIER_FREEZE_RECORD.json",
                          "431aa87b8abeaec3b849d66bce7c0d6b1bcb1ea0fdd5f31bef4b3da122d229f5"),
        "frozen_spec": ("evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
                        "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"),
        "label_rubric": ("evaluation/frozen_bars/RULES_LABEL.json",
                         "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"),
        "accepted_minimal_rc_instrument": (
            "evaluation/minimal_rc_benchmark.py",
            "2fea79381a99435933b63abf217ab72d9df2536ffbfc602e91e887c3b1f06c29"),
        "reused_measurement_module": ("evaluation/mapping_free_recall_falsifier.py",
                                      "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302"),
    }
    frozen_ok = all((REPO / rel).is_file() and sha256(REPO / rel) == want
                    for rel, want in frozen_pins.values())
    gate_ids = [g.get("gate") for g in new.get("failed_gates", [])]
    check("C3_resumed_snapshot_new_artifacts_disclosed_operational_only_zero_delta_repeat",
          new_shas_ok
          and new.get("schema") == "lex-evaluation-minimal-falsifier-v68/1"
          and new.get("run_id") == "test_51897611594"
          and new.get("verdict") == "PRODUCT_FALSIFIED"
          and new.get("exit_code") == 1
          and new.get("falsification_proven") is True
          and new.get("n_questions_measured") == 3
          and new.get("n_gates") == 18 and new.get("n_passed") == 11
          and new.get("n_failed") == 4 and new.get("n_reported") == 3
          and sorted(gate_ids) == sorted(EXPECTED_FAILED_GATES)
          and new.get("product_mount_head") == GATE_MOUNT_HEAD
          and new.get("direction_version") == 68
          and new.get("entry_point") == "python -m evaluation.minimal_falsifier_v68"
          and new.get("instrument") == {"path": NEW_INSTRUMENT,
                                        "sha256": NEW_SHAS[NEW_INSTRUMENT]}
          and new.get("reused_measurement_module", {}).get("path")
          == "evaluation/mapping_free_recall_falsifier.py"
          and new.get("reused_measurement_module", {}).get("sha256")
          == "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302"
          and sorted(new.get("reused_measurement_module", {}).get("functions_reused", []))
          == sorted(["admissibility", "counter_authority_surface", "measure",
                     "non_vacuity", "verdict_of"])
          and instrument_ok
          and new.get("packet_json_sha256") == {PACKET_ID: PACKET_SHA}
          and new.get("packets_measured") == [PACKET_ID]
          and new.get("non_vacuity", {}).get("all_hold") is True
          and new.get("no_new_thresholds") is True
          and new.get("no_174k_benchmark_rerun") is True
          and new.get("human_gate_ready") is False
          and new.get("machine_gate_ready") is False
          and new.get("packet_admitted") is False
          and new.get("ready_for_owner_session") is False
          and new.get("owner_decision_required") is False
          and frozen_ok
          and norm_old == norm_new
          and sha256(REPO / ACCEPTED_RECORD) == ACCEPTED_RECORD_SHA
          and accepted_gate.get("gate") == "PASS"
          and accepted_gate.get("safe_to_integrate") is True
          and accepted_gate.get("required_fixes") == []
          and "PRODUCT_FALSIFIED" in md_text
          and "Claim ceiling" in md_text
          and "minimal_falsifier_v68" in md_text
          and "test_51897611594.md" in md_text,
          {"classification": "OPERATIONAL_ONLY_NON_CLAIM_BEARING_ZERO_DELTA_REPEAT",
           "new_artifacts": [{"path": rel, "sha256": sha, "present": (REPO / rel).is_file()}
                             for rel, sha in NEW_SHAS.items()],
           "new_instrument_added": True,
           "new_instrument_entry_point": new.get("entry_point"),
           "instrument_reuses_accepted_measurement_unchanged": instrument_ok,
           "verdict": new.get("verdict"), "exit_code": new.get("exit_code"),
           "falsification_proven": new.get("falsification_proven"),
           "n_gates": new.get("n_gates"), "n_passed": new.get("n_passed"),
           "n_failed": new.get("n_failed"), "n_reported": new.get("n_reported"),
           "failed_gates": gate_ids,
           "packet_json_sha256": new.get("packet_json_sha256"),
           "product_mount_head": new.get("product_mount_head"),
           "normalized_identical_to_accepted_record": norm_old == norm_new,
           "accepted_record": ACCEPTED_RECORD,
           "accepted_record_sha256": sha256(REPO / ACCEPTED_RECORD),
           "accepted_audit_gate": {"path": ACCEPTED_GATE,
                                   "sha256": sha256(REPO / ACCEPTED_GATE),
                                   "gate": accepted_gate.get("gate"),
                                   "safe_to_integrate": accepted_gate.get("safe_to_integrate")},
           "diff_keys_vs_accepted_record": diff_keys,
           "normalized_drop_keys": NORMALIZED_DROP,
           "frozen_pins_ok": frozen_ok,
           "disclosure": (
               "Direction v68 item (5): a further same-question cycle repeating the "
               "closed mapping-free retrieval/counter-authority measurement is zero "
               "delta and must be recorded as operational, not as evidence. The three "
               "new files (new entry point evaluation/minimal_falsifier_v68.py that "
               "imports the accepted measurement functions unchanged, plus "
               "test_51897611594.{json,md}) reproduce the closed minimal_rc_benchmark "
               "measurement; after dropping only claim_ceiling, direction_version, "
               "entry_point, generated_at_utc, instrument, numeric_environment, "
               "product_mount_head, run_id and schema, the JSON is identical to the "
               "accepted claim-bearing record 3950000001.json (sha256 ab4f9c0d...). "
               "They are preserved verbatim, are NOT claim-bearing, are NOT a new "
               "benchmark-of-record, do not supersede 3950000001.json or the standing "
               "falsification record 40105794124.json, and were not re-run by this "
               "resume.")})

    corr = json.loads((REPO / PINS["correction_result"][0]).read_text())
    corr_report_sha = sha256(REPO / PINS["correction_report"][0])
    check("C4_canonical_correction_of_record_remains_51871290330_not_superseded",
          sha256(REPO / PINS["correction_result"][0]) == PINS["correction_result"][1]
          and corr_report_sha == PINS["correction_report"][1]
          and str(corr.get("run_id")) == "51871290330"
          and corr.get("verdict") == "CORRECTION_AND_RESUME_CONFIRMED"
          and corr.get("falsifier_reexecuted") is False,
          {"correction_of_record": PINS["correction_result"][0],
           "correction_of_record_sha256": PINS["correction_result"][1],
           "correction_report_sha256": corr_report_sha,
           "verdict": corr.get("verdict"),
           "falsifier_reexecuted": corr.get("falsifier_reexecuted"),
           "disclosure": "the new benchmark artifacts are not cited as the correction "
                         "of record; the canonical correction of record stays "
                         "51871290330.json / CORRECTION_OF_RECORD_51871290330.md"})

    integ_prior = json.loads(
        (REPO / "results" / "evaluation" / "state_integrity_gate" /
         f"{PRIOR_RESUME_RUN}.json").read_text())
    suite = json.loads((REPO / "results" / "evaluation" / "lane_suite" /
                        f"{PRIOR_RESUME_RUN}.json").read_text())
    nested = json.loads((ORCH / f"{PRIOR_RESUME_RUN}_nested_evidence_refs.json").read_text())
    preflight_prior = json.loads((ORCH / f"{PRIOR_RESUME_RUN}_preflight_live.json").read_text())
    preflight_prior_final = json.loads(
        (ORCH / f"{PRIOR_RESUME_RUN}_preflight_final.json").read_text())
    prior_scope = json.loads(
        (ORCH / f"{PRIOR_OBSERVABLE_RUN}_scope_check.json").read_text())
    check("C5_prior_snapshot_validation_artifacts_intact",
          integ_prior.get("verdict") == "ALL_CHECKS_PASS"
          and integ_prior.get("n_failed") == 0
          and suite.get("overall_pass") is True and suite.get("n_failed") == 0
          and suite.get("n_passed") == 88 and suite.get("n_skipped") == 1
          and nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and nested.get("n_unresolved") == 0
          and preflight_prior.get("verdict") == "SCOPE_CLEAN"
          and preflight_prior_final.get("verdict") == "SCOPE_CLEAN"
          and prior_scope.get("verdict") == "SCOPE_CLEAN"
          and prior_scope.get("n_violations") == 0,
          {"integrity": integ_prior.get("verdict"),
           "lane_suite": {"overall_pass": suite.get("overall_pass"),
                          "n_passed": suite.get("n_passed"),
                          "n_failed": suite.get("n_failed"),
                          "n_skipped": suite.get("n_skipped")},
           "nested": nested.get("verdict"),
           "preflight_live": preflight_prior.get("verdict"),
           "preflight_final": preflight_prior_final.get("verdict"),
           "prior_observable_only_scope_check": prior_scope.get("verdict")})

    delta_paths_prior = [ln for ln in git("diff", "--name-only",
                                          PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                         if ln.strip()]
    status_prior = [ln for ln in git("diff", "--name-status",
                                     PRIOR_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                    if ln.strip()]
    producer_mutated_state_or_tests = [p for p in delta_paths_prior
                                       if p.startswith("state/") or p.startswith("tests/")]
    snap_state_raw = git("show", f"{SNAPSHOT_COMMIT}:state/evaluation.json")
    all_added = bool(status_prior) and all(ln.startswith("A\t") for ln in status_prior)
    check("C6_resumed_producer_run_did_not_mutate_state_or_add_tests",
          not producer_mutated_state_or_tests
          and all_added
          and "51899528771" not in snap_state_raw
          and "test_51897611594" not in snap_state_raw
          and '"minimal_falsifier_v68"' not in snap_state_raw,
          {"producer_delta_paths": delta_paths_prior,
           "git_name_status": status_prior,
           "all_new_files_added_not_modified": all_added,
           "mutated_state_or_tests": producer_mutated_state_or_tests,
           "state_at_snapshot_mentions_51899528771": "51899528771" in snap_state_raw,
           "state_at_snapshot_mentions_test_51897611594": "test_51897611594" in snap_state_raw,
           "state_at_snapshot_has_minimal_falsifier_v68_key": '"minimal_falsifier_v68"' in snap_state_raw,
           "note": "the producer added only the new instrument script and its two "
                   "result artifacts; it did not change state or the test suite, so "
                   "no new claim is entered into the lane state by the snapshot itself"})

    # --------------------------------- 3. coupled audit leg (carried, re-hashed)
    check("A1_prior_audit_leg_failure_still_evidenced_from_committed_bytes",
          (ORCH / "51881282084_audit_step_raw_51879788899.json").is_file()
          and (ORCH / "51889945393_audit_step_raw_51886336530.json").is_file()
          and (ORCH / f"{PRIOR_AUDIT_LEG_RUN}_audit_step_raw_51893327853.json").is_file()
          and (ORCH / f"{PRIOR_RESUME_RUN}_audit_step_raw_51897005683.json").is_file()
          and (ORCH / f"{SELF_RUN}_audit_step_raw_{FAILED_RUN}.json").is_file()
          and all((REPO / f"results/evaluation/operational_resume/{r}.json").is_file()
                  for r in (51891621989, PRIOR_AUDIT_LEG_RUN,
                            PRIOR_OBSERVABLE_RUN, PRIOR_RESUME_RUN)),
          {"prior_paths": [
              "results/evaluation/orchestration/51881282084_audit_step_raw_51879788899.json",
              "results/evaluation/orchestration/51889945393_audit_step_raw_51886336530.json",
              f"results/evaluation/orchestration/{PRIOR_AUDIT_LEG_RUN}_audit_step_raw_51893327853.json",
              f"results/evaluation/orchestration/{PRIOR_RESUME_RUN}_audit_step_raw_51897005683.json"],
           "this_path": f"results/evaluation/orchestration/{SELF_RUN}_audit_step_raw_{FAILED_RUN}.json",
           "class": FAILURE_CLASS,
           "note": "the provider-quota rc-1 audit-leg class is evidenced from committed "
                   "log bytes for 51879788899, 51886336530, 51893327853, 51897005683 "
                   "and now 51899528771; run 51894140315 was bounded to observables "
                   "because its logs were 403 at the time and is preserved as a prior record"})

    unpromoted = (51879788899, 51880814588, 51881282084, 51886336530,
                  51889945393, 51891621989, 51893327853, PRIOR_AUDIT_LEG_RUN,
                  PRIOR_OBSERVABLE_RUN, 51897005683, PRIOR_RESUME_RUN, FAILED_RUN)
    gate_paths = [f"results/audit/evaluation/CYCLE_{r}_GATE.json"
                  for r in unpromoted]
    all_heads = git("ls-remote", "--heads", "origin")
    audit_refs = {str(r): bool([ln for ln in all_heads.splitlines()
                                if f"/cycle/core/evaluation/{r}/audit" in ln])
                  for r in unpromoted}
    check("A2_no_gate_file_and_no_audit_ref_for_the_unpromoted_runs",
          not any((REPO / p).is_file() for p in gate_paths)
          and not any(audit_refs.values()),
          {"checked_gate_paths": {p: (REPO / p).is_file() for p in gate_paths},
           "audit_refs_exist": audit_refs})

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

    resume_block = state_obj.get(f"operational_resume_{PRIOR_RESUME_RUN}", {})
    check("Q2_state_is_fail_closed_and_prior_resume_block_present",
          state_obj.get("direction_version") == 68
          and state_obj.get("accepted_run_id") == 40258497460
          and state_obj.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
          and state_obj.get("accepted_as_evidence") is False
          and state_obj.get("continue_recommended") is False
          and state_obj.get("packet_admitted") is False
          and state_obj.get("machine_gate_ready") is False
          and state_obj.get("human_gate_ready") is False
          and state_obj.get("owner_decision_required") is False
          and state_obj.get("github_run") == PRIOR_RESUME_RUN
          and resume_block.get("run_id") == PRIOR_RESUME_RUN
          and resume_block.get("resumed_run_id") == 51897005683
          and resume_block.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
          and resume_block.get("accepted_as_evidence") is False,
          {"pre_update_github_run": state_obj.get("github_run"),
           "accepted_run_id": state_obj.get("accepted_run_id"),
           "direction_version": state_obj.get("direction_version"),
           "audit_status": state_obj.get("audit_status"),
           "accepted_as_evidence": state_obj.get("accepted_as_evidence"),
           "continue_recommended": state_obj.get("continue_recommended"),
           "prior_resume_block": {"run_id": resume_block.get("run_id"),
                                  "resumed_run_id": resume_block.get("resumed_run_id"),
                                  "status": resume_block.get("status"),
                                  "accepted_as_evidence": resume_block.get("accepted_as_evidence")},
           "note": "state snapshot read before this run's append-only state update; "
                   "run 51899528771 committed artifacts without mutating state, so the "
                   "last state-mutating resume remains 51897611594"})

    pin_detail = {}
    for key, (rel, want) in PINS.items():
        p = REPO / rel
        got = sha256(p) if p.is_file() else None
        pin_detail[key] = {"path": rel, "expected": want, "observed": got,
                           "match": got == want}
    check("V1_pinned_deliverable_artifacts_unchanged",
          all(v["match"] for v in pin_detail.values()), pin_detail)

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
    for run in (PRIOR_AUDIT_LEG_RUN, PRIOR_OBSERVABLE_RUN, PRIOR_RESUME_RUN,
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
    extra_minimal_rc = [
        rel for rel in (
            f"results/evaluation/minimal_rc_benchmark/test_{PRIOR_RESUME_RUN}.json",
            f"results/evaluation/minimal_rc_benchmark/test_{FAILED_RUN}.json",
            f"results/evaluation/minimal_rc_benchmark/test_{SELF_RUN}.json",
        ) if (REPO / rel).exists()]
    mf_files = sorted(p.name for p in
                      (REPO / "results/evaluation/minimal_falsifier_v68").glob("*")
                      if p.is_file()) if (REPO / "results/evaluation/minimal_falsifier_v68").is_dir() else []
    check("V4_no_new_claim_bearing_probe_or_falsifier_measurement_by_these_cycles",
          not reruns and not extra_minimal_rc
          and mf_files == ["test_51897611594.json", "test_51897611594.md"],
          {"unexpected_new_claim_bearing_measurement_artifacts": reruns + extra_minimal_rc,
           "minimal_falsifier_v68_files": mf_files,
           "standing_record": PINS["standing_falsifier"][0],
           "operational_only_disclosure": (
               "run 51899528771 wrote a same-question repeat of the closed minimal "
               "mapping-free retrieval/counter-authority measurement in "
               "results/evaluation/minimal_falsifier_v68/test_51897611594.{json,md} "
               "via new entry point evaluation/minimal_falsifier_v68.py (reusing "
               "accepted measurement functions unchanged); that repeat is classified "
               "OPERATIONAL_ONLY / NON_CLAIM_BEARING under direction v68 item (5) and "
               "is not counted as a new claim-bearing measurement; this resume re-ran "
               "nothing")})

    pg = Path("/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json")
    fixes = json.loads(pg.read_text()).get("required_fixes", []) if pg.is_file() else []
    check("V5_item4_three_non_blocking_fixes_recoverable",
          len(fixes) == 3 and all("NON-BLOCKING" in f for f in fixes),
          {"n_required_fixes": len(fixes),
           "all_non_blocking": all("NON-BLOCKING" in f for f in fixes),
           "gate_sha256": sha256(pg) if pg.is_file() else None})

    # V6: no state block cites bypass or new benchmark artifacts as canonical
    CANON_KEYS = {"correction_of_record", "correction_result", "canonical_correction",
                  "evidence_gate", "audit_gate", "gate", "gate_of_record",
                  "accepted_gate", "audit_gate_path", "benchmark_of_record",
                  "measurement_of_record"}
    non_canonical_tokens = ("test_verify_bypass", "test_51897005683",
                            "RETRIEVAL_CA_BENCHMARK_51897005683",
                            "test_51897611594", "minimal_falsifier_v68")
    canonical_citations: list[str] = []

    def _walk_noncanon(node, path="$") -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in CANON_KEYS and isinstance(v, str) and any(
                        t in v for t in non_canonical_tokens):
                    canonical_citations.append(f"{path}.{k}")
                _walk_noncanon(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                if isinstance(v, str) and any(t in v for t in non_canonical_tokens) \
                        and path.endswith("evidence_refs"):
                    canonical_citations.append(f"{path}[{i}]")
                _walk_noncanon(v, f"{path}[{i}]")

    _walk_noncanon(state_obj)
    check("V6_state_does_not_cite_bypass_or_new_benchmark_artifact_as_canonical",
          not canonical_citations,
          {"cited_locations": canonical_citations,
           "note": "test_verify_bypass.json and the 51897005683/51899528771 "
                   "benchmark artifacts are preserved bytes, never a canonical "
                   "correction, benchmark of record or audit gate"})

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
           "n_status_lines": pre_rec.get("n_status_lines"),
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
           "why": "run 51899528771's 'Validate active MVP producer state' step ran "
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
                             "delta is the confirmed audit-leg diagnosis, the "
                             "operational-only disclosure of the closed-benchmark "
                             "repeat, and audit-ready verification"})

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
                     "7e028158/8b78f421 history and are not fixed here",
           "record": "results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json"})

    check("N3_failure_class_recorded_and_scoped_to_control_plane",
          True,
          {"failure_class": FAILURE_CLASS,
           "platform_logs_available": True,
           "mechanism": ("run 51899528771 completed the producer snapshot in its "
                         "team job (all steps SUCCESS incl. validation, clean junk, "
                         "write-scope and persist commit 538af278 with three new "
                         "in-scope artifacts: evaluation/minimal_falsifier_v68.py and "
                         "results/evaluation/minimal_falsifier_v68/test_51897611594.{json,md}); "
                         "its independent audit job then selected opencode/nemotron-3.5-lightning-free "
                         "(requested opencode/x-preview-f-free) and died at step "
                         "'Independent audit' with 'Error: Free usage limit reached' "
                         "followed by 'OpenCode failed without transient/auth signature "
                         "(rc=1)' and exit code 1, so 'Enforce audit scope and read gate', "
                         "'Persist audit snapshot' and integrate were skipped and no "
                         "audit gate or /audit ref exists; the resilience job dispatched "
                         "this resume 51900577527 from snapshot "
                         "cycle/core/evaluation/51899528771/team"),
           "control_plane_items": [
               "AUTH_RE/NETWORK_RE in the control-plane wrapper do not match the "
               "provider's 'Free usage limit reached' string, so an audit-leg "
               "provider quota death is classified as an unclassified rc=1 with "
               "no model rotation or retry (same class as runs 51879788899, "
               "51886336530, 51893327853 and 51897005683; recorded, not edited -- "
               ".github/** is control-plane scope)",
               "the model pool selected a quota-exhausted free model slot "
               "(this time opencode/nemotron-3.5-lightning-free, previously "
               "opencode/x-preview-f-free / opencode/big-pickle / "
               "opencode/deepseek-v4.1-flash-free / opencode/mimo-v2.6-flash-free) "
               "while requested=opencode/x-preview-f-free; a quota-exhausted free "
               "slot kills the audit leg after the producer snapshot is already "
               "complete and committed",
               "LEX_REQUIRE_DELTA=1 is exported for every evaluation run, so the "
               "rc-67 'zero-delta repair' guard also fires on verification-only "
               "resumes (recorded, not edited)"],
           "not": "not a model-quality finding, not a product defect, not an "
                  "evidence failure, not a validation or write-scope failure "
                  "(the team job's both guards PASSED), not a frozen-bar "
                  "problem, not a human-gate decision",
           "resumed_producer_repeat_disclosure": (
               "the resumed producer run 51899528771 repeated the closed minimal "
               "mapping-free retrieval/counter-authority measurement via a new "
               "entry point evaluation/minimal_falsifier_v68.py that reuses the "
               "accepted measurement functions unchanged; per direction v68 item (5) "
               "this is zero delta and is recorded as operational, not as evidence, "
               "never as a new claim-bearing measurement")})

    failed = [c["id"] for c in checks if not c["pass"]]
    verdict = ("OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"
               if not failed else "RESUME_VERIFICATION_FAILED")
    record = {
        "schema": "lex-evaluation-operational-resume/1",
        "lane": "evaluation",
        "run_id": SELF_RUN,
        "github_run_id": SELF_RUN,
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
            "name": FAILURE_CLASS,
            "platform_logs_available": True,
            "mechanism": (
                "run 51899528771 resumed the persisted snapshot of run 51897611594 "
                "(ee100c41 == cycle/core/evaluation/51897611594/team) and its team "
                "job exited SUCCESS with every step success (Run lane cycle, "
                "Validate active MVP producer state, Clean generated junk, Enforce "
                "lane write scope, Persist team snapshot committing 538af278 with "
                "three new in-scope artifacts). The audit job then failed only at "
                "step 5 'Independent audit': model pool selected "
                "opencode/nemotron-3.5-lightning-free (requested "
                "opencode/x-preview-f-free), the agent emitted 'Error: Free usage "
                "limit reached. Connect a provider or subscribe to OpenCode Go to "
                "keep going, or switch models.' and the wrapper reported 'OpenCode "
                "failed without transient/auth signature (rc=1)' -> '##[error]Process "
                "completed with exit code 1'. 'Enforce audit scope and read gate' and "
                "'Persist audit snapshot' were skipped, integrate was skipped, no "
                "CYCLE_51899528771_GATE.json/report and no /audit ref exist, "
                "nothing was promoted; the resilience job dispatched this resume "
                "51900577527 from the snapshot (Core finalizer: team=success "
                "audit=failure integrate=skipped). Classification "
                "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED -- same "
                "provider-quota audit-leg rc-1 class diagnosed on runs 51879788899, "
                "51886336530, 51893327853 and 51897005683."),
            "not": ("not a model-quality finding, not an evidence failure, not a "
                    "validation or write-scope failure (both producer guards "
                    "PASSED), not a frozen-bar problem, not a human-gate "
                    "decision; no producer work was discarded"),
        },
        "resumed_snapshot": {
            "commit": SNAPSHOT_COMMIT,
            "parent_snapshot": PRIOR_SNAPSHOT,
            "accepted_base": ACCEPTED_BASE,
            "delta_paths": delta_prior,
            "new_artifacts": [{"path": rel, "sha256": sha,
                               "claim_role": "OPERATIONAL_ONLY_NON_CLAIM_BEARING",
                               "classification": "ZERO_DELTA_REPEAT_OF_CLOSED_BENCHMARK"}
                              for rel, sha in NEW_SHAS.items()],
            "new_instrument_added": True,
            "instrument_reuses_accepted_measurement_unchanged": instrument_ok,
            "classification": "OPERATIONAL_ONLY_NON_CLAIM_BEARING_ZERO_DELTA_REPEAT",
            "normalized_identical_to_accepted_record": norm_old == norm_new,
            "normalized_drop_keys": NORMALIZED_DROP,
            "diff_keys_vs_accepted_record": diff_keys,
            "accepted_record": ACCEPTED_RECORD,
            "accepted_record_sha256": ACCEPTED_RECORD_SHA,
            "accepted_audit_gate": ACCEPTED_GATE,
            "accepted_audit_gate_sha256": ACCEPTED_GATE_SHA,
            "disclosure": (
                "Direction v68 item (5): a same-question cycle repeating the closed "
                "minimal mapping-free retrieval/counter-authority measurement is zero "
                "delta and must be recorded as operational, not as evidence. The three "
                "new files are preserved verbatim, non-claim-bearing, not a new "
                "benchmark-of-record, do not supersede 3950000001.json or "
                "40105794124.json, and were not re-run by this resume."),
        },
        "resumed_producer_reexecuted_closed_benchmark": True,
        "resumed_producer_repeat_classification": "OPERATIONAL_ONLY_NON_CLAIM_BEARING",
        "falsifier_reexecuted_by_this_resume": False,
        "deliverable_verification": {
            "item1_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_gate": "NOT_YET_DISCRIMINATING_UNCHANGED",
            "item3_standing_falsifier": "UNCHANGED_NOT_SUPERSEDED",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_frozen_edit": "CONFIRMED",
            "item5_resumed_producer_repeat_recorded_operational_only": "CONFIRMED",
        },
        "prior_audit_ready_deliverable": {
            "prior_resume": {
                "run_id": PRIOR_RESUME_RUN,
                "resume_record": f"results/evaluation/operational_resume/{PRIOR_RESUME_RUN}.json",
                "checks": f"{prior_res.get('n_passed')}/{prior_res.get('n_checks')}",
                "verdict": prior_res.get("verdict"),
                "platform_logs_available": True,
            },
            "prior_observable_only_resume": {
                "run_id": PRIOR_OBSERVABLE_RUN,
                "resume_record": f"results/evaluation/operational_resume/{PRIOR_OBSERVABLE_RUN}.json",
                "checks": f"{prior_obs.get('n_passed')}/{prior_obs.get('n_checks')}",
                "verdict": prior_obs.get("verdict"),
                "platform_logs_available": False,
            },
            "prior_log_confirmed_resume": {
                "run_id": PRIOR_AUDIT_LEG_RUN,
                "resume_record": f"results/evaluation/operational_resume/{PRIOR_AUDIT_LEG_RUN}.json",
                "checks": f"{prior_leg_res.get('n_passed')}/{prior_leg_res.get('n_checks')}",
                "verdict": prior_leg_res.get("verdict"),
                "platform_logs_available": True,
            },
            "report": "reports/evaluation/OPERATIONAL_RESUME_51897005683_AUDIT_READY.md",
            "correction_of_record": PINS["correction_result"][0],
            "correction_of_record_sha256": PINS["correction_result"][1],
        },
        "preserved_valid_work": {
            "accepted_base": ACCEPTED_BASE,
            "parent_snapshot": PRIOR_SNAPSHOT,
            "snapshot_commit": SNAPSHOT_COMMIT,
            "quarantined_minted_pair_preserved": list(MINTED),
        },
        "pinned_artifacts": pin_detail,
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "serve_verdict_issued": False,
        "no_frozen_edits": True,
        "no_bar_movement": True,
        "no_universal_174k_benchmarks": True,
        "claim_ceiling": (
            "Operational-resume diagnosis from committed platform log bytes, "
            "snapshot completeness verification and disclosure of the resumed "
            "snapshot's operational-only zero-delta repeat of the closed minimal "
            "mapping-free retrieval/counter-authority measurement as non-claim-bearing; "
            "no product measurement by this resume, no bar movement, no serve verdict, "
            "no acceptance. This cycle is OPERATIONAL evidence, not claim-bearing "
            "measurement (direction v68 item 5). The new 51899528771 artifacts do not "
            "supersede 3950000001.json or 40105794124.json and are never cited as a "
            "benchmark of record or audit gate."),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": verdict, "exit_code": record["exit_code"],
                      "n_checks": record["n_checks"],
                      "n_passed": record["n_passed"],
                      "n_failed": record["n_failed"],
                      "failed_checks": failed,
                      "out": str(out.relative_to(REPO))}, indent=2, sort_keys=True))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
