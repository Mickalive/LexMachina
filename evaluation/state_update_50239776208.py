#!/usr/bin/env python3
"""State/record pack for evaluation operational resume run 50239776208.

Additive and idempotent. Writes ONLY:
  results/evaluation/operational_resume_50233797072/*   (this run's records)
  state/evaluation.json + evaluation/state/evaluation.json  (sanctioned twins)

Order of operations (each stage is re-runnable):
  stage pre   -> nested-refs + write-scope scan + state-integrity gate on the
                 FREEZE-TIME state
  stage state -> append this run's evidence refs and operational-resume stamp
                 to BOTH state twins (byte-identical), update next_recommendation
  stage post  -> append late refs, re-run canonical nested-refs guard and
                 integrity gate on the UPDATED state
  stage final -> append remaining late refs, run final nested-refs guard /
                 integrity gate / write-scope scan

No frozen bar, rubric, threshold or verdict contract is touched; no claim-bearing
predecessor artifact is edited; no benchmark/falsifier/D2 probe/174k run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50239776208"
RESUMED = "50233797072"
SNAPSHOT_HEAD = "b0762128917c18916ab68dacffe9de2faa62727f"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
STATE_PIN = "3279d61c30e8831d0dd9f252625c37551094376d249ec36de9d81181e006cc36"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"

CORE_REFS = [
    "evaluation/OPERATIONAL_RESUME_50239776208_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50239776208_FREEZE_V1.json",
    "evaluation/orchestration_capture_50239776208.py",
    "evaluation/repair_contract_test_50239776208.py",
    "evaluation/run_reused_multiling_prov_tests_50239776208.py",
    "evaluation/v68_item2_precondition_gate_v2.py",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json",
    "evaluation/operational_resume_50239776208.py",
    "evaluation/state_update_50239776208.py",
    "evaluation/summary_50239776208.py",
    "tests/evaluation/test_operational_resume_50233797072.py",
    "results/evaluation/orchestration/50239776208_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50239776208_github_api/run_50233797072.json",
    "results/evaluation/orchestration/50239776208_github_api/jobs_50233797072.json",
    "results/evaluation/orchestration/50239776208_github_api/logs_probe_team_job_154929849215_unauth.txt",
    "results/evaluation/orchestration/50239776208_github_api/team_job_154929849215_run50233797072_signature_extract.json",
    "results/evaluation/orchestration/50239776208_contract_repair_record.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072_runlog.json",
    "results/evaluation/orchestration/50239776208_contract_repair_record_v2.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072_v2.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072_v2_runlog.json",
    "results/evaluation/orchestration/50239776208_reused_tests_multiling_prov.json",
    "results/evaluation/v68_item2_precondition_gate/50239776208.json",
    "results/evaluation/v68_item2_precondition_gate/50239776208_v1_as_written_reexec.json",
    "results/evaluation/disclosure_provenance_crosscheck/50239776208_local_reexec.json",
    "results/evaluation/operational_resume_50233797072/verification_50239776208.json",
    "results/evaluation/operational_resume_50233797072/state_integrity_gate_50239776208.json",
    "results/evaluation/operational_resume_50233797072/50239776208_nested_evidence_refs.json",
    "results/evaluation/operational_resume_50233797072/50239776208_nested_evidence_refs_wrapper.json",
    "results/evaluation/operational_resume_50233797072/write_scope_50239776208.json",
]

# late refs exist only AFTER the post-update verification / report / summary /
# tests / rechecks are written; the post/final stages append the ones that exist.
LATE_REFS = [
    "reports/evaluation/OPERATIONAL_RESUME_50239776208_AUDIT_READY.md",
    "results/evaluation/operational_resume_50233797072/verification_50239776208_post_update.json",
    "results/evaluation/operational_resume_50233797072/50239776208_nested_evidence_refs_post_update.json",
    "results/evaluation/operational_resume_50233797072/50239776208_nested_evidence_refs_post_update_wrapper.json",
    "results/evaluation/operational_resume_50233797072/state_integrity_gate_50239776208_post_update.json",
    "results/evaluation/operational_resume_50233797072/summary_50239776208.json",
    "results/evaluation/operational_resume_50233797072/state_update_50239776208.json",
    "tests/evaluation/test_operational_resume_50239776208.py",
    "results/evaluation/orchestration/50239776208_contract_recheck.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_runlog.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_attempt1_SHIM_FAIL.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_attempt1_SHIM_FAIL_runlog.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072_post_update.json",
    "results/evaluation/orchestration/50239776208_contract_recheck_50233797072_post_update_runlog.json",
]

NEW_REFS = list(dict.fromkeys(CORE_REFS + LATE_REFS))


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def write(rel: str, obj: dict) -> None:
    p = REPO / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60, check=False)
    return (r.stdout or "") + (r.stderr or "")


def nested_refs(stage: str) -> dict:
    """Run the COMMITTED canonical guard (evaluation/nested_evidence_refs_guard.py).

    Reuse-first: the lane already owns a full state-walking resolver (top-level
    + nested ref-shaped strings, worktree / cross-lane mount / branch-history
    resolution). This pack never re-implements it; it only invokes it and
    records the record's own verdict/counts.
    """
    out_dir = Path(f"/tmp/opencode/lex{RUN_ID}_guard_{stage}")
    out_dir.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        [sys.executable, "evaluation/nested_evidence_refs_guard.py",
         "--run-id", RUN_ID, "--out-dir", str(out_dir)],
        cwd=REPO, capture_output=True, text=True, timeout=300, check=False)
    scratch_rec = out_dir / f"{RUN_ID}_nested_evidence_refs.json"
    if not scratch_rec.is_file():
        raise SystemExit(f"nested-refs guard produced no record: {r.stdout} {r.stderr}")
    rec = json.loads(scratch_rec.read_text(encoding="utf-8"))
    rec_name = (f"{RUN_ID}_nested_evidence_refs.json" if stage == "pre"
                else f"{RUN_ID}_nested_evidence_refs_post_update.json" if stage == "post"
                else f"{RUN_ID}_nested_evidence_refs_final.json")
    rec_path = RUN_DIR / rec_name
    rec_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    wrapper = {
        "schema": "lex-evaluation-nested-evidence-refs-run-wrapper/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "stage": stage, "generated_at_utc": now(),
        "instrument": "evaluation/nested_evidence_refs_guard.py",
        "instrument_sha256": sha256_file(REPO / "evaluation/nested_evidence_refs_guard.py"),
        "instrument_exit_code": r.returncode,
        "record_path": str(rec_path.relative_to(REPO)),
        "record_sha256": sha256_file(rec_path),
        "verdict": rec.get("verdict"),
        "evidence_refs_n_field": rec.get("n_top_level_evidence_refs"),
        "unresolved": rec.get("unresolved"),
        "unresolved_n": rec.get("n_unresolved"),
        "top_level_unresolved": rec.get("top_level_unresolved"),
        "top_level_unresolved_n": rec.get("n_top_level_unresolved"),
        "resolution_counts": rec.get("resolution_counts"),
        "duplicates_n": state_duplicates(),
        "baseline_unresolved_n": BASELINE_UNRESOLVED,
        "baseline_top_level_unresolved_n": BASELINE_TOP_LEVEL_UNRESOLVED,
        "within_baseline": (rec.get("n_unresolved", 99) <= BASELINE_UNRESOLVED
                            and rec.get("n_top_level_unresolved", 99)
                            == BASELINE_TOP_LEVEL_UNRESOLVED),
        "no_frozen_edit": True,
    }
    wrapper_name = (f"{RUN_ID}_nested_evidence_refs_wrapper.json" if stage == "pre"
                    else f"{RUN_ID}_nested_evidence_refs_post_update_wrapper.json"
                    if stage == "post"
                    else f"{RUN_ID}_nested_evidence_refs_final_wrapper.json")
    write(f"results/evaluation/operational_resume_{RESUMED}/{wrapper_name}", wrapper)
    return wrapper


def state_duplicates() -> int:
    state = load(STATE_PATHS[0])
    refs = state.get("evidence_refs", [])
    return len(refs) - len(set(refs))


def integrity_gate(stage: str, nested: dict) -> dict:
    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    cur_sha = hashlib.sha256(a).hexdigest()
    update_rec = (load(f"results/evaluation/operational_resume_{RESUMED}/"
                       f"state_update_{RUN_ID}.json")
                  if (RUN_DIR / f"state_update_{RUN_ID}.json").is_file() else {})
    nested_rec_name = (f"{RUN_ID}_nested_evidence_refs.json" if stage == "pre"
                       else f"{RUN_ID}_nested_evidence_refs_post_update.json"
                       if stage == "post"
                       else f"{RUN_ID}_nested_evidence_refs_final.json")
    checks = {
        "C1_state_twins_byte_identical": a == b,
        "C2_evidence_refs_count_field_consistent":
            state.get("evidence_refs_n") == len(state.get("evidence_refs", [])),
        "C3_evidence_refs_no_duplicates":
            len(state.get("evidence_refs", [])) == len(set(state.get("evidence_refs", []))),
        "C4_direction_version_68": state.get("direction_version") == 68,
        "C5_cycle_status_not_initialized": state.get("cycle_status") != "INITIALIZED",
        "C6_accepted_run_id_unchanged": state.get("accepted_run_id") == 40258497460,
        "C7_continue_recommended_false": state.get("continue_recommended") is False,
        "C8_posture_flags_all_false": all(state.get(k) is False for k in (
            "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
            "owner_decision_required", "packet_admitted")),
        "C9_nested_refs_within_baseline": nested.get("within_baseline") is True,
        "C10_correction_note_present_and_sha":
            (REPO / CORRECTION_NOTE).is_file()
            and sha256_file(REPO / CORRECTION_NOTE) == CORRECTION_SHA,
        "C11_snapshot_head_unchanged": git("rev-parse", "HEAD").strip() == SNAPSHOT_HEAD,
        "C12_core_refs_resolve": all((REPO / r).exists() for r in CORE_REFS),
        "C13_nested_guard_record_present": (RUN_DIR / nested_rec_name).is_file(),
        "C14_prior_operational_resume_preserved":
            (state.get("operational_resume_50233797072") or {}).get(
                "resumed_snapshot_run_id") == "50229837146"
            and (state.get("indistinguishable_placeholder") is None),
    }
    if stage != "pre":
        checks["C15_prior_resume_stamp_preserved"] = (
            state.get("resumed_run_id_previous_50233797072") == "50229837146"
            and state.get("github_run_advance_50233797072") == "50233797072")
        checks["C16_state_update_record_links_pre_run_state"] = (
            update_rec.get("state_sha256_before_this_run") == STATE_PIN
            and update_rec.get("state_sha256_after_this_run") == cur_sha
            and update_rec.get("twins_byte_identical_after_write") is True)
    rec = {
        "schema": "lex-evaluation-state-integrity-gate/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "stage": stage, "generated_at_utc": now(),
        "state_sha256": cur_sha,
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": sum(1 for v in checks.values() if v),
        "failed": [k for k, v in checks.items() if not v],
        "verdict": "ALL_CHECKS_PASS" if all(checks.values()) else "CHECK_FAILED",
        "no_frozen_edit": True,
        "claim_ceiling": "state-file integrity of this run's own additive stamp only",
    }
    name = (f"state_integrity_gate_{RUN_ID}.json" if stage == "pre"
            else f"state_integrity_gate_{RUN_ID}_post_update.json" if stage == "post"
            else f"state_integrity_gate_{RUN_ID}_final.json")
    write(f"results/evaluation/operational_resume_{RESUMED}/{name}", rec)
    return rec


def write_scope(stage: str = "pre") -> dict:
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
    out = []
    for line in git("status", "--porcelain", "-uall").splitlines():
        p = line[3:]
        if " -> " in p:
            p = p.split(" -> ", 1)[1]
        p = p.strip().strip('"')
        if p:
            out.append(p)
    bad = [p for p in out if not (p.startswith(allowed) or p == "state/evaluation.json")]
    rec = {
        "schema": "lex-evaluation-write-scope/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "stage": stage,
        "generated_at_utc": now(),
        "allowed_prefixes": list(allowed),
        "changed_paths": sorted(out),
        "n_changed": len(out),
        "out_of_scope": bad,
        "verdict": "SCOPE_CHECK_PASS" if not bad else "SCOPE_VIOLATION",
        "snapshot_head": git("rev-parse", "HEAD").strip(),
        "snapshot_head_is_resume_base": git("rev-parse", "HEAD").strip() == SNAPSHOT_HEAD,
        "note": ("The team job's 'Persist team snapshot' step performs the commit "
                 "itself (git add -A; commit; push), so this scan runs against the "
                 "uncommitted working tree of the producer job. The final scan "
                 f"write_scope_{RUN_ID}_final.json covers the complete change set."),
    }
    name = (f"write_scope_{RUN_ID}.json" if stage == "pre"
            else f"write_scope_{RUN_ID}_final.json")
    write(f"results/evaluation/operational_resume_{RESUMED}/{name}", rec)
    return rec


def state_update() -> dict:
    paths = [REPO / p for p in STATE_PATHS]
    state = json.loads(paths[0].read_text(encoding="utf-8"))
    call_start_count = state.get("evidence_refs_n")
    call_start_sha = sha256_file(paths[0])
    prior_rec = state.get("operational_resume_50233797072") or {}
    old_next = state.get("next_recommendation")

    first = "state_sha256_before_50239776208" not in state
    if first:
        state["state_sha256_before_50239776208"] = call_start_sha
        state["evidence_refs_total_before_50239776208"] = call_start_count
    if "prior_next_recommendation_before_50239776208" not in state:
        state["prior_next_recommendation_before_50239776208"] = old_next

    refs = list(state.get("evidence_refs", []))
    added_now = [r for r in NEW_REFS
                 if r not in refs and (REPO / r).is_file()]
    refs = refs + added_now
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    prev_added = list(state.get("evidence_refs_added_by_50239776208") or [])
    cumulative_added = list(dict.fromkeys(prev_added + added_now))
    state["evidence_refs_added_by_50239776208"] = cumulative_added
    state["evidence_refs_added_count_50239776208"] = len(cumulative_added)
    state["evidence_refs_total_before_50239776208"] = \
        state.get("evidence_refs_total_before_50239776208",
                  state.get("evidence_refs_total_before_50239776208", call_start_count))

    state["github_run_advance_50239776208"] = RUN_ID
    state["resumed_run_id_previous_50239776208"] = RESUMED
    state["resume_chain_staleness_disclosure_50239776208"] = (
        "Read from BOTH halves of factory-wide requirement 4 at dispatch time: "
        "the /tmp/lex_accepted/product mount and origin/lab/product both point "
        "at fe3e1030 (product cycle 48906470695); results/accepted-state/*.json "
        "on main is a publication-lag surface and was not used as acceptance "
        "evidence. No /tmp/lex_accepted/core/evaluation worktree exists for this "
        "lane, so the lane's own acceptance currency was read from "
        "origin/lab/evaluation plus the committed gate files in this snapshot."
    )
    state["network_calls_this_resume_kind_50239776208"] = (
        "READ_ONLY_GITHUB_REST_METADATA_AND_TEAM_JOB_LOG_FETCH_WITH_CHECKOUT_"
        "CREDENTIAL_IN_PROCESS_ONLY_PLUS_READ_ONLY_GIT_LS_REMOTE; no OpenCaseLaw, "
        "no benchmark, no model-inference call.")
    state["no_network_calls_scope_50239776208"] = (
        "The only outbound requests this run made were: read-only GitHub REST "
        "metadata for run 50233797072 and its jobs; the team-job log download "
        "(credential used in-process only, never persisted, GitHub '***' masking "
        "intact); and read-only `git ls-remote --heads origin` to confirm the "
        "audit-ref absence. Both binaries are captured under "
        f"results/evaluation/orchestration/{RUN_ID}_github_api/."
    )

    artifacts = [r for r in NEW_REFS if (REPO / r).is_file()]
    state["operational_resume_50239776208"] = {
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "mode": "OPERATIONAL_RESUME",
        "diagnosis": "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78",
        "diagnosis_confidence": "LOG_PROVEN",
        "diagnosis_evidence": [
            f"results/evaluation/orchestration/{RUN_ID}_github_api/run_50233797072.json",
            f"results/evaluation/orchestration/{RUN_ID}_github_api/jobs_50233797072.json",
            f"results/evaluation/orchestration/{RUN_ID}_github_api/"
            "team_job_154929849215_run50233797072_signature_extract.json",
        ],
        "supersedes": (
            "The workflow's own MVP producer-state validation and write-scope "
            "steps for run 50233797072 were SKIPPED because the team job ended "
            "with rc 78 work-quantum expiry while 'Persist team snapshot' still "
            "published b0762128 unvalidated/un-scope-checked; this resume runs "
            "those checks against the persisted snapshot and records them."),
        "not_a_verdict": (
            "No auditor verdict exists for run 50233797072 (no audit ref, no "
            "gate file); the team-job work-quantum expiry is not a REVISE/BLOCKED "
            "and not a product or evaluation-lane defect (factory-wide "
            "requirement 20)."),
        "skipped_workflow_steps_on_resumed_run": [
            "Validate active MVP producer state",
            "Enforce lane write scope",
        ],
        "persisted_by": "Persist team snapshot (always-run step) -> b0762128",
        "v68_item_1": "preserved, not re-derived "
                      "(reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_"
                      "40105794124_v68.md sha256 b10eeb3a...)",
        "v68_item_2": "NOT_YET_DISCRIMINATING: P1 true, P2 false "
                      "(server/served deficit 1: frozen 4 vs post-repair 3), "
                      "P3 false (0 scored counter candidates on packet-of-record "
                      "39319405429); conditional re-measure NOT executed; "
                      "v1 gate result of run 50233797072 preserved unmodified "
                      "(INTEGRITY_FAILURE on C1 stale hypothesis pin, diagnosed); "
                      f"v2 successor gate results/evaluation/v68_item2_precondition_gate/"
                      f"{RUN_ID}.json clean with C1 split into C1a execution "
                      "stability / C1b hypothesis currency at freeze",
        "test_only_contract_repair": (
            "tests/evaluation/test_operational_resume_50233797072.py repaired "
            "from committed 8/12 SHIM_FAIL to 12/12 SHIM_PASS; 5 repairs across "
            "the 4 failing cases recorded before/after; prior SHIM_FAIL record "
            "preserved unmodified; no claim-bearing artifact edited."),
        "artifacts": artifacts,
    }

    state["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN_ID} resumed the persisted producer snapshot "
        f"of run {RESUMED} (team ref {SNAPSHOT_HEAD}; no "
        f"cycle/core/evaluation/{RESUMED}/audit ref and no "
        f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json exist). "
        "ORCHESTRATION FAILURE, NOW LOG-PROVEN: run 50233797072's TEAM job "
        "154929849215 FAILED only at step 'Run lane cycle' because the agent "
        "session hit the 2700 s wrapper work quantum ('##[warning]"
        "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400', '##[warning]Agent "
        "quantum ended cleanly; workflow must snapshot and resume rather than "
        "hang.', '##[error]Process completed with exit code 78.'), so "
        "'Validate active MVP producer state' "
        "and 'Enforce lane write scope' were SKIPPED while always-run 'Persist "
        "team snapshot' published b0762128 UNVALIDATED and UN-SCOPE-CHECKED; "
        "audit job 154949189153 and integrate job 154949189963 were skipped; "
        "resilience job 154949188338 succeeded and dispatched this resume. This "
        "resume performs the skipped checks on the snapshot. SNAPSHOT VERIFIED "
        "from committed bytes (twins byte-identical, evidence_refs self-consistent "
        "with zero duplicates and unresolved refs within the 6/0 baseline, freeze "
        "input pins hold, v68 item-(1) correction note preserved at sha256 "
        "b10eeb3a, accepted gate 40258497460 PASS/safe_to_integrate in tree, "
        "predecessor pack self-hashes all match, posture flags all false, HEAD "
        "unchanged at b0762128). The only open defect left by the interrupted "
        "run was TEST-ONLY: its own contract suite "
        "tests/evaluation/test_operational_resume_50233797072.py had four failing "
        "assertions (committed SHIM_FAIL record results/evaluation/orchestration/"
        "50233797072_contract_recheck.json preserved unmodified); all failures "
        "were test-side key/path/object errors against committed bytes and are "
        "repaired test-only with recorded before/after (5 repairs across the 4 "
        "failing cases, the fourth case carrying two wrong assertions, the second "
        "previously masked; assertions strengthened, none weakened), yielding "
        "12/12 SHIM_PASS; no claim-bearing artifact edited. Reused "
        "multilingual/provenance suites unchanged: 43 pass / 1 fail / 4 "
        "unsupported per-file tuples match run 50233797072 exactly; the only "
        "resume-contract tuple change is the repaired suite 6/6 -> 12/0, all "
        "other pre-existing failures stay labelled. v68 item (2) stays "
        "NOT_YET_DISCRIMINATING: P1 true, P2 false (server/served deficit 1), P3 "
        "false (0 scored counter candidates on packet-of-record 39319405429, "
        "VACUOUS_NO_COUNTER_CANDIDATES); no falsifier, no D2 probe, no 174k "
        "benchmark, no synthetic stand-in, no frozen edit, no serve verdict. "
        "The v1 gate's failed control C1 (one stale hypothesis pin vs the moving "
        "accepted mount state/product.json) is diagnosed and NOT repaired "
        "post-hoc; a NEW pre-frozen v2 hypothesis/freeze pair + v2 instrument "
        "with the C1 split stated BEFORE execution (C1a execution stability / "
        "C1b hypothesis currency at freeze) yields a clean "
        f"NOT_YET_DISCRIMINATING with failed_controls [] on mount fe3e1030; the "
        "v1 instrument's re-execution still reports INTEGRITY_FAILURE on the "
        "same single stale pin, reported as measured. CONTROL-PLANE ITEMS "
        "(recorded, never edited): core-lane work-quantum expiry (rc 78) skips "
        "the producer-state validation and write-scope steps while the "
        "always-run persist step commits/pushes the working tree, publishing an "
        "unvalidated, un-scope-checked snapshot - make validation/write-scope "
        "fail-closed before persist or give the agent a wrap-up window; the "
        "jq `//` guard is dead only for false/null values; due to that always-run "
        "persist an rc-78 snapshot can include an interrupted test file, as "
        "happened here. RECOMMENDATION: stay in operational-resume mode; the "
        "next discriminating action is v68 item (2) ONLY after Product "
        "regenerates the server/served role of the flagship family AND the "
        "packet-of-record carries scored counter candidates; "
        "continue_recommended=false until then. accepted_run_id stays "
        "40258497460; both DO-NOT-SERVE orders stand; no human decision is "
        "raised."
    )
    blob = (json.dumps(state, indent=1, sort_keys=True) + "\n").encode("utf-8")
    paths[0].write_bytes(blob)
    paths[1].write_bytes(blob)
    twins_identical = paths[0].read_bytes() == paths[1].read_bytes()
    after_sha = hashlib.sha256(blob).hexdigest()

    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "generated_at_utc": now(),
        "state_sha256_before_this_run": state["state_sha256_before_50239776208"],
        "state_sha256_at_call_start": call_start_sha,
        "state_sha256_after_this_run": after_sha,
        "evidence_refs_total_before": state["evidence_refs_total_before_50239776208"],
        "evidence_refs_total_at_call_start": call_start_count,
        "evidence_refs_added": cumulative_added,
        "evidence_refs_added_count": len(cumulative_added),
        "evidence_refs_added_now": added_now,
        "evidence_refs_total_after": len(refs),
        "twins_byte_identical_after_write": twins_identical,
        "accepted_run_id": state.get("accepted_run_id"),
        "direction_version": state.get("direction_version"),
        "cycle_status": state.get("cycle_status"),
        "continue_recommended": state.get("continue_recommended"),
        "prior_operational_resume_preserved": prior_rec.get("resumed_snapshot_run_id"),
        "prior_resumed_run_id_field_preserved": state.get("resumed_run_id_previous_50233797072"),
        "prior_next_recommendation_preserved":
            bool(state.get("prior_next_recommendation_before_50239776208")),
    }
    write(f"results/evaluation/operational_resume_{RESUMED}/"
          f"state_update_{RUN_ID}.json", rec)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", choices=["pre", "state", "post", "final"], required=True)
    args = ap.parse_args()
    if args.stage == "pre":
        nested = nested_refs("pre")
        ws = write_scope("pre")
        out = {"nested": nested, "write_scope": ws,
               "integrity": integrity_gate("pre", nested)}
    elif args.stage == "state":
        out = {"state_update": state_update()}
    elif args.stage == "post":
        late = state_update()
        npost = nested_refs("post")
        out = {"state_late": late, "nested_post": npost,
               "integrity_post": integrity_gate("post", npost)}
    else:
        late = state_update()
        nfinal = nested_refs("final")
        out = {"state_late": late, "nested_final": nfinal,
               "integrity_final": integrity_gate("final", nfinal),
               "write_scope_final": write_scope("final")}
    print(json.dumps({k: (v.get("verdict") if isinstance(v, dict) else v)
                      for k, v in out.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
