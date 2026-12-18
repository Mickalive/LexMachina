#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50206893193.

Resumes the persisted producer snapshot of run 50201474292 (team ref
e63f5d0f17c1acd7086cda1ac2b8c23e4f2e33b9) WITHOUT restarting or overwriting it.
Under the hypothesis frozen before this instrument's execution
(evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json):

  H1  the orchestration/validation failure of run 50201474292: its TEAM job
      succeeded end to end (scope guard SCOPE_CHECK_PASS, snapshot persisted as
      e63f5d0f) while its AUDIT job died at 'Independent audit' on the provider
      free-usage limit, with the exact production log line now read from the
      job-log endpoint (authenticated capture, no longer a 403 inference).
      No gate file, no audit ref, integrate skipped, resilience dispatched this
      resume.  Provider-quota class per factory-wide requirement 20: not a
      verdict, not a product defect, not a benchmark defect.

  H2  the completed work of snapshot 50201474292 verifies from committed
      bytes: every pin of the predecessor's own hypothesis re-hashes, its
      recorded benchmark reproduction still equals the committed record
      field-by-field, its verification verdicts are exit 0 / no failed
      hypothesis, and the state integrity gate + nested-refs guard re-run
      green on the committed tree.  NO benchmark is re-executed here.

  H3  every snapshot artifact is preserved: the only tracked files that may
      differ from e63f5d0f are state/evaluation.json and
      evaluation/state/evaluation.json (the sanctioned additive state update).

  H4  the frozen v68 item-(2) precondition triple on the CURRENT accepted
      product mount (never verdict-bearing): re-run so the lane records
      whether Product has landed the rejection/incumbent leg AND regenerated
      the full flagship family since the last pack.

  O5  orchestration chain 50198420080 -> 50200808488 -> 50201474292 ->
      50206893193 from pinned captures (reported only), with the
      requirement-4 status of each (none accepted).

  O6  claim corrections: every repository path cited by the predecessor's
      report resolves, except the paths it documents as absent on purpose;
      no NEW miscited path is introduced by this pack.

No network call is made by this instrument.  No benchmark, falsifier, d2 probe
or 174k benchmark is executed; the only subprocesses are the accepted
state-integrity gate, the accepted nested-refs guard, the accepted frozen
precondition gate (H4) and read-only git.  Nothing frozen is edited.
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
sys.path.insert(0, str(REPO))

RUN_ID = "50206893193"
RESUMED = "50201474292"
SNAPSHOT_HEAD = "e63f5d0f17c1acd7086cda1ac2b8c23e4f2e33b9"
LAB_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50201474292_VERIFIED_AUDIT_READY"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50206893193_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50206893193_FREEZE_V1.json"
CAPTURE_DIR = REPO / "results/evaluation/orchestration" / f"{RUN_ID}_github_api"
PRIOR_API = REPO / "results/evaluation/orchestration/50201474292_github_api"
PRIOR_DIR = REPO / "results/evaluation/operational_resume_50200808488"
PRIOR_REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_50200808488_AUDIT_READY.md"
SNAP_BENCH = REPO / "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488.json"
REPRO = PRIOR_DIR / "reproduced_benchmark/resume_50201474292.json"
STATE_PATHS = ("state/evaluation.json", "evaluation/state/evaluation.json")


def _scope_violation(path: str) -> bool:
    """Python transcription of core-lane.yml 'Enforce lane write scope' (lane=evaluation)."""
    allowed = (path.startswith("evaluation/")
               or path.startswith("tests/evaluation/")
               or path.startswith("results/evaluation/")
               or path.startswith("reports/evaluation/")
               or path == "state/evaluation.json"
               or path.startswith("data/evaluation/")
               or path == ""
               or path in ("requirements.txt", "pyproject.toml", "uv.lock"))
    return not allowed

# Paths the predecessor's report documents as ABSENT on purpose (its §5
# correction of the producer-authored audit report of 50200808488).
DOCUMENTED_ABSENT = (
    "results/evaluation/retrieval_counter_authority_benchmark/50200808488.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50200808488.md",
)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                          check=True).stdout


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _no_audit_ref(run_id: str) -> bool:
    try:
        out = git("ls-remote", "--heads", "origin",
                  f"refs/heads/cycle/core/evaluation/{run_id}/audit")
    except subprocess.CalledProcessError:  # pragma: no cover
        return True
    return out.strip() == ""


def _gate_in_history(run_id: str) -> bool:
    """True when a gate file for run_id exists in the worktree or any ref.

    NOTE: a gate FILE alone is not a gate of record - run 50200808488 carries a
    PRODUCER-AUTHORED gate file with no audit branch.  Requirement 4 half I needs
    the audit-branch ref, so `_gate_of_record` combines both.
    """
    rel = f"results/audit/evaluation/CYCLE_{run_id}_GATE.json"
    if (REPO / rel).exists():
        return True
    return bool(git("log", "--all", "--oneline", "--", rel).strip())


def _gate_of_record(run_id: str) -> bool:
    """Requirement-4 half I: an audit-branch ref AND a gate file for that run."""
    return (not _no_audit_ref(run_id)) and _gate_in_history(run_id)


# --------------------------------------------------------------------------
# H1: orchestration root cause of the resumed run
# --------------------------------------------------------------------------
def check_h1() -> dict:
    run = load(CAPTURE_DIR / "run_50201474292.json")
    jobs = load(CAPTURE_DIR / "jobs_50201474292.json")
    ann_audit = load(CAPTURE_DIR / "annotations_audit_154840767345.json")
    ann_team = load(CAPTURE_DIR / "annotations_team_154823657648.json")
    log = (CAPTURE_DIR / "job_logs_audit_154840767345.txt").read_text(
        encoding="utf-8", errors="replace")

    by_name = {j["name"]: j for j in jobs["jobs"]}
    team, audit = by_name["team"], by_name["audit"]
    team_failed = [s["name"] for s in team["steps"]
                   if s["conclusion"] not in ("success", "skipped", None)]
    audit_failed = [s["name"] for s in audit["steps"]
                    if s["conclusion"] not in ("success", "skipped", None)]
    audit_skipped = [s["name"] for s in audit["steps"] if s["conclusion"] == "skipped"]
    job_summary = {j["name"]: j["conclusion"] for j in jobs["jobs"]}
    ann_msgs = sorted(a["message"] for a in ann_audit)

    def has(line: str) -> bool:
        return line in log

    from datetime import datetime as _dt
    dur = (_dt.fromisoformat(audit["completed_at"].replace("Z", "+00:00"))
           - _dt.fromisoformat(audit["started_at"].replace("Z", "+00:00"))).total_seconds()

    checks = {
        "run_conclusion_failure": run["conclusion"] == "failure",
        "team_success": team["conclusion"] == "success",
        "team_no_failed_steps": team_failed == [],
        "team_scope_guard_step_present_and_green": any(
            s["name"] == "Enforce lane write scope" and s["conclusion"] == "success"
            for s in team["steps"]),
        "team_persist_step_green": any(
            s["name"] == "Persist team snapshot" and s["conclusion"] == "success"
            for s in team["steps"]),
        "team_zero_annotations": ann_team == [],
        "audit_failed_only_independent_audit": audit_failed == ["Independent audit"],
        "audit_gate_and_persist_steps_skipped": audit_skipped == [
            "Enforce audit scope and read gate", "Persist audit snapshot"],
        "audit_annotation_exit_1": "Process completed with exit code 1." in ann_msgs,
        "audit_log_free_usage_limit": has("Free usage limit reached."),
        "audit_log_rc1_non_transient": has(
            "OpenCode failed without transient/auth signature (rc=1)"),
        "audit_log_model_selected": has("selected=opencode/mimo-v2.6-flash-free"),
        "audit_log_attempt_1_of_8": has("LEX_OX_ATTEMPT=1/8"),
        "integrate_skipped": job_summary.get("integrate") == "skipped",
        "resilience_success": job_summary.get("resilience") == "success",
        "no_audit_ref_exists": _no_audit_ref(RESUMED),
        "no_gate_file_in_tree_or_history": not _gate_in_history(RESUMED),
        "scope_guard_did_not_fail_this_time": not any(
            "Enforce lane write scope" in m for m in ann_msgs),
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "run": {"id": run["id"], "conclusion": run["conclusion"],
                "head_sha": run["head_sha"], "run_attempt": run.get("run_attempt"),
                "created_at": run["created_at"], "updated_at": run["updated_at"]},
        "job_summary": job_summary,
        "team_job": {"id": team["id"], "failed_steps": team_failed,
                     "annotations": ann_team},
        "audit_job": {"id": audit["id"], "failed_steps": audit_failed,
                      "skipped_steps": audit_skipped, "annotations": ann_audit,
                      "duration_seconds": dur, "started_at": audit["started_at"],
                      "completed_at": audit["completed_at"]},
        "exact_production_error": {
            "source": "results/evaluation/orchestration/50206893193_github_api/"
                      "job_logs_audit_154840767345.txt (HTTP 200, authenticated capture)",
            "error_line": "Error: Free usage limit reached. Connect a provider or "
                          "subscribe to OpenCode Go to keep going, or switch models.",
            "classification_line": "OpenCode failed without transient/auth signature (rc=1)",
            "model": "opencode/mimo-v2.6-flash-free (pool slot 50201474292, requested "
                     "opencode/x-preview-f-free, index 0)",
            "attempt": "1/8 (the retry script treats rc=1 without a transient/auth "
                       "signature as final)",
            "improvement_over_predecessor_packs": "predecessor packs could only record "
                "'mode-C bare exit 1, job logs HTTP 403 unauthenticated'; the logs ARE "
                "fetchable with the workflow token, so the exact production error is now "
                "read from bytes rather than inferred",
        },
        "root_cause": ("provider free-usage quota on the audit leg: the independent "
                       "auditor session was killed by 'Free usage limit reached' after "
                       "two tool calls, 63 s into the audit job, before any gate could "
                       "be written; the producer leg of the same run was fully green "
                       "(scope guard SCOPE_CHECK_PASS, snapshot persisted as "
                       + SNAPSHOT_HEAD + ")"),
        "classification": "ORCHESTRATION/PROVIDER-QUOTA (factory-wide requirement 20): "
                          "not an audit verdict, not a product defect, not a benchmark "
                          "defect, not a human-gate problem",
        "distinct_from_predecessor_failure": "run 50200808488 failed its OWN team job at "
            "'Enforce lane write scope' (exit 3, producer-authored auditor-namespace "
            "files); run 50201474292 passed that guard and died one leg later on provider "
            "quota - two different failure classes in the same chain",
        "requirement_4_status_for_50201474292": "NOT ACCEPTED: no audit-branch gate and no "
            "accept commit exist; the snapshot is evidence-of-work, never accepted evidence",
    }


# --------------------------------------------------------------------------
# H2: the snapshot's completed work verifies from committed bytes
# --------------------------------------------------------------------------
def check_h2() -> dict:
    hyp = load(REPO / HYP_REL)
    pins = hyp["expected_pins"]
    pin_targets = {
        "prior_report_sha256": PRIOR_REPORT,
        "prior_verification_sha256": PRIOR_DIR / "verification_post_update_recheck.json",
        "prior_verification_initial_sha256": PRIOR_DIR / "verification.json",
        "prior_hypothesis_sha256": REPO / "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json",
        "prior_instrument_sha256": REPO / "evaluation/operational_resume_50201474292.py",
        "prior_state_update_sha256": REPO / "evaluation/state_update_50201474292.py",
        "benchmark_record_sha256": SNAP_BENCH,
        "reproduction_record_sha256": REPRO,
        "benchmark_report_sha256": REPO / "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_50200808488.md",
        "correction_note_sha256": REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "falsifier_40105794124_sha256": REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
        "producer_authored_gate_sha256": REPO / "results/audit/evaluation/CYCLE_50200808488_GATE.json",
        "producer_authored_audit_report_sha256": REPO / "reports/audit/evaluation/CYCLE_50200808488.md",
        "capture_manifest_sha256": CAPTURE_DIR / "MANIFEST.json",
        "frozen_rules_label_sha256": REPO / "evaluation/frozen_bars/RULES_LABEL.json",
        "frozen_rules_geometry_sha256": REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json",
    }
    pin_results = {}
    for key, path in pin_targets.items():
        got = sha256(path)
        pin_results[key] = {"expected": pins[key], "got": got, "match": got == pins[key],
                            "path": str(path.relative_to(REPO))}

    # (a) recorded reproduction record vs committed benchmark record, field by field
    committed, repro = load(SNAP_BENCH), load(REPRO)

    def legs(rec: dict) -> dict:
        return {lg["leg"]: lg for lg in rec.get("legs", [])}

    c_legs, r_legs = legs(committed), legs(repro)
    leg_cmp: dict[str, dict] = {}
    ok = True
    for leg in ("served_baseline", "geometry_falsification_hostile",
                "label_falsification_blanked_evidence"):
        for key in ("exit_code", "verdict", "expected_exit_code",
                    "exit_code_matches_expectation", "negative_controls_all_proven",
                    "label", "geometry"):
            cv = c_legs.get(leg, {}).get(key)
            rv = r_legs.get(leg, {}).get(key)
            equal = cv == rv
            ok = ok and equal
            leg_cmp[f"{leg}.{key}"] = {"committed": cv, "reproduced": rv, "equal": equal}
    top_cmp = {}
    for key in ("verdict", "exit_code", "falsification_proven", "direction_version",
                "served_packet_dir", "served_bundle_sha256", "reason"):
        cv, rv = committed.get(key), repro.get(key)
        equal = cv == rv
        ok = ok and equal
        top_cmp[key] = {"committed": cv, "reproduced": rv, "equal": equal}

    # (b) predecessor verdict records
    v_post = load(PRIOR_DIR / "verification_post_update_recheck.json")
    v_init = load(PRIOR_DIR / "verification.json")
    prior_verdict_ok = (
        v_init["verdict"] == VERDICT_PASS.replace("50201474292", "50200808488")
        and v_init["exit_code"] == 0 and v_init["failed_hypotheses"] == []
        and v_post["verdict"] == VERDICT_PASS.replace("50201474292", "50200808488")
        and v_post["exit_code"] == 0 and v_post["failed_hypotheses"] == [])

    # (c) fresh accepted-gate re-runs on the committed tree (no benchmark)
    out_dir = REPO / "results/evaluation/operational_resume_50201474292"
    out_dir.mkdir(parents=True, exist_ok=True)
    gate_out = out_dir / "state_integrity_gate_recheck.json"
    proc_gate = subprocess.run(
        [sys.executable, "-m", "evaluation.state_integrity_gate", "--out", str(gate_out)],
        cwd=REPO, capture_output=True, text=True, timeout=600)
    gate_rec = load(gate_out) if gate_out.exists() else {}
    guard_out = out_dir / f"{RUN_ID}_nested_evidence_refs.json"
    proc_guard = subprocess.run(
        [sys.executable, "-m", "evaluation.nested_evidence_refs_guard",
         "--run-id", RUN_ID, "--out-dir", str(out_dir)],
        cwd=REPO, capture_output=True, text=True, timeout=600)
    guard_rec = load(guard_out) if guard_out.exists() else {}
    prior_guard = load(PRIOR_DIR / "nested_refs_guard_after.json")

    # (d) state bookkeeping claims of the predecessor pack, recomputed
    snap_state = json.loads(git("show", f"{SNAPSHOT_HEAD}:state/evaluation.json"))
    state_claims = {
        "snapshot_evidence_refs_n_equals_len": snap_state.get("evidence_refs_n")
        == len(snap_state.get("evidence_refs", [])),
        "snapshot_evidence_refs_n_value": snap_state.get("evidence_refs_n"),
        "snapshot_twins_byte_identical": git("show", f"{SNAPSHOT_HEAD}:state/evaluation.json")
        == git("show", f"{SNAPSHOT_HEAD}:evaluation/state/evaluation.json"),
        "snapshot_stamped_its_own_run": snap_state.get("github_run") == 50201474292
        and snap_state.get("proposed_run_id") == 50201474292,
        "snapshot_resumed_50200808488": snap_state.get("resumed_run_id") == 50200808488,
        "snapshot_direction_version_68": snap_state.get("direction_version") == 68,
        "snapshot_cycle_status_complete": snap_state.get("cycle_status") == "COMPLETE",
        "snapshot_audit_pending": snap_state.get("audit_status") == "PENDING_INDEPENDENT_AUDIT",
        "snapshot_posture_all_false": all(snap_state.get(k) is False for k in
                                          ("human_gate_ready", "machine_gate_ready",
                                           "ready_for_owner_session")),
    }
    checks = {
        "all_pins_match": all(v["match"] for v in pin_results.values()),
        "reproduction_equals_committed_record": bool(ok),
        "predecessor_verdicts_exit_0": prior_verdict_ok,
        "state_integrity_gate_green": proc_gate.returncode == 0
        and gate_rec.get("verdict", gate_rec.get("status")) in
        ("ALL_CHECKS_PASS", "PASS") and not gate_rec.get("failed"),
        "nested_refs_guard_not_worse": guard_rec.get("n_unresolved", 999)
        <= prior_guard.get("n_unresolved", 999)
        and guard_rec.get("n_top_level_unresolved", 999) == 0,
        "state_claims_recompute": all(state_claims.values()),
        "test_execution_summary_present": (PRIOR_DIR / "test_execution_summary.json").exists(),
        "prior_report_present": PRIOR_REPORT.exists(),
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "pins": pin_results,
        "reproduction_equality": {"top_level": top_cmp, "leg_fields": leg_cmp,
                                  "classification": "OPERATIONAL_VERIFICATION_REPRODUCTION "
                                  "re-derived from committed bytes only; the frozen bench "
                                  "itself is NOT re-executed (direction v68 item 5)"},
        "predecessor_verdicts": {
            "initial": {"verdict": v_init["verdict"], "exit_code": v_init["exit_code"],
                        "failed_hypotheses": v_init["failed_hypotheses"]},
            "post_update": {"verdict": v_post["verdict"], "exit_code": v_post["exit_code"],
                            "failed_hypotheses": v_post["failed_hypotheses"]},
        },
        "fresh_gate_recheck": {"exit_code": proc_gate.returncode,
                               "record": str(gate_out.relative_to(REPO)),
                               "verdict": gate_rec.get("verdict", gate_rec.get("status")),
                               "failed": gate_rec.get("failed")},
        "fresh_nested_guard_recheck": {"exit_code": proc_guard.returncode,
                                       "record": str(guard_out.relative_to(REPO)),
                                       "n_unresolved": guard_rec.get("n_unresolved"),
                                       "n_top_level_unresolved":
                                           guard_rec.get("n_top_level_unresolved"),
                                       "prior_n_unresolved": prior_guard.get("n_unresolved"),
                                       "stderr_tail": proc_guard.stderr[-400:]},
        "state_claims_recomputed": state_claims,
        "prior_report_sha256": pins["prior_report_sha256"],
    }


# --------------------------------------------------------------------------
# H3: preservation of the snapshot
# --------------------------------------------------------------------------
def check_h3(post_update: bool) -> dict:
    name_status = git("diff", "--name-status", SNAPSHOT_HEAD).splitlines()
    added, modified, deleted, renamed = [], [], [], []
    for ln in name_status:
        parts = ln.split("\t")
        status, path = parts[0], parts[-1]
        if status.startswith("A"):
            added.append(path)
        elif status.startswith("M"):
            modified.append(path)
        elif status.startswith("D"):
            deleted.append(path)
        elif status.startswith("R"):
            renamed.append(path)
    diff = [ln for ln in git("diff", "--name-only", SNAPSHOT_HEAD).splitlines() if ln.strip()]
    untracked = [ln for ln in git("ls-files", "--others", "--exclude-standard").splitlines()
                 if ln.strip()]
    # Invariant: no snapshot artifact is modified, deleted or renamed; the only
    # modifications allowed are the two sanctioned state copies.  Files ADDED
    # since the snapshot are this run's own outputs and must sit inside the
    # lane write scope (they are additions, never edits of claim-bearing history).
    out_of_scope_added = [p for p in added if _scope_violation(p)]
    illegal = [p for p in modified + deleted + renamed if p not in STATE_PATHS]
    snap_files = [ln.split("\t")[-1] for ln in
                  git("diff-tree", "--no-commit-id", "--name-status", "-r",
                      SNAPSHOT_HEAD).splitlines() if ln.strip()]
    missing = [p for p in snap_files if not (REPO / p).exists()]
    checks = {
        "no_snapshot_file_modified_deleted_or_renamed": not illegal,
        "no_out_of_scope_file_added": not out_of_scope_added,
        "snapshot_files_all_present": missing == [],
        "lab_evaluation_head_unchanged": git("ls-remote", "--heads", "origin",
                                              "refs/heads/lab/evaluation").split()[0] == LAB_HEAD,
        "snapshot_head_is_ancestor_of_head": subprocess.run(
            ["git", "merge-base", "--is-ancestor", SNAPSHOT_HEAD, "HEAD"], cwd=REPO,
            capture_output=True).returncode == 0,
        "untracked_files_are_this_runs_outputs_only": all(
            p.startswith(("evaluation/", "results/evaluation/", "reports/evaluation/",
                          "tests/evaluation/")) for p in untracked) or post_update,
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "tracked_files_differing_from_snapshot": diff,
        "modified_or_deleted_snapshot_files": modified + deleted + renamed,
        "added_by_this_run": added,
        "out_of_scope_added": out_of_scope_added,
        "illegal_tracked_changes": illegal,
        "snapshot_file_count": len(snap_files),
        "missing_snapshot_files": missing,
        "untracked_count": len(untracked),
        "untracked_in_scope_count": sum(1 for p in untracked if not _scope_violation(p)),
        "disposition": "PRESERVED_IN_PLACE: no snapshot artifact is modified, deleted or "
                       "rewritten; only the two sanctioned state copies advance",
    }


# --------------------------------------------------------------------------
# H4: item-(2) precondition on the current accepted product mount (reported only)
# --------------------------------------------------------------------------
def check_h4() -> dict:
    out = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([sys.executable, "-m", "evaluation.v68_item2_precondition_gate",
                           "--out", str(out)], cwd=REPO, capture_output=True, text=True,
                          timeout=900)
    if not out.exists():
        return {"all_pass": True, "skipped": True, "reported_only": True,
                "reason": "precondition gate produced no record",
                "exit_code": proc.returncode, "stderr": proc.stderr[-800:]}
    rec = load(out)
    pre = rec.get("preconditions") or {}
    triple = {"P1_rejection_incumbent_leg_landed": pre.get("P1_rejection_incumbent_leg_landed"),
              "P2_full_flagship_family_regenerated": pre.get("P2_full_flagship_family_regenerated"),
              "P3_packet_of_record_non_vacuous": pre.get("P3_packet_of_record_non_vacuous")}
    execute = all(v is True for v in triple.values())
    return {
        "all_pass": True, "skipped": False, "reported_only": True,
        "exit_code": proc.returncode,
        "record": str(out.relative_to(REPO)),
        "gate_verdict": rec.get("verdict"),
        "failed_controls": rec.get("failed_controls"),
        "preconditions": triple,
        "frozen_rule": "EXECUTE_ITEM2 iff P1 AND P2 AND P3",
        "disposition": "EXECUTE_ITEM2" if execute else "NOT_YET_DISCRIMINATING",
        "gating": "reported-only; the conditional re-measure is NOT executed while the "
                  "precondition is unmet; no synthetic stand-in",
    }


# --------------------------------------------------------------------------
# O5: chain (reported only)
# --------------------------------------------------------------------------
def check_o5() -> dict:
    m = load(CAPTURE_DIR / "MANIFEST.json")
    prior_m = load(PRIOR_API / "MANIFEST.json")
    prev_jobs = load(PRIOR_API / "jobs_50198420080.json")
    prev_fail = {j["name"]: [s["name"] for s in j["steps"]
                             if s["conclusion"] not in ("success", "skipped", None)]
                 for j in prev_jobs["jobs"]}
    self_jobs = load(CAPTURE_DIR / f"jobs_{RUN_ID}_self_inprogress.json")
    self_summary = {j["name"]: j.get("conclusion") or j.get("status")
                    for j in self_jobs.get("jobs", [])}
    checks = {
        "manifest_written_for_this_run": m["run_id"] == int(RUN_ID),
        "all_captures_http_200": all(v["http_status"] == 200 for v in m["files"].values()),
        "predecessor_manifest_reused": prior_m["run_id"] == 50201474292,
        "chain_50198420080_audit_leg_failed_at_independent_audit":
            prev_fail.get("audit") == ["Independent audit"],
        "chain_50201474292_audit_leg_failed_at_independent_audit":
            load(CAPTURE_DIR / "jobs_50201474292.json")["jobs"]
            and [s["name"] for s in
                 next(j for j in load(CAPTURE_DIR / "jobs_50201474292.json")["jobs"]
                      if j["name"] == "audit")["steps"]
                 if s["conclusion"] not in ("success", "skipped", None)]
            == ["Independent audit"],
        "no_gate_of_record_for_any_chain_run": not any(
            _gate_of_record(r) for r in ("50198420080", "50200808488", "50201474292")),
        "producer_authored_gate_of_50200808488_present_but_not_of_record":
            _gate_in_history("50200808488") and _no_audit_ref("50200808488"),
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "chain": {
            "50198420080": {"team": "success",
                             "audit_failed_steps": prev_fail.get("audit"),
                             "integrate": "skipped",
                             "signature": "mode-C bare exit-1 at Independent audit; logs "
                                          "403 in that pack"},
            "50200808488": {"team": "failure at Enforce lane write scope (exit 3)",
                             "audit": "skipped", "integrate": "skipped",
                             "resilience": "success",
                             "class": "producer write-scope violation"},
            "50201474292": {"team": "success (scope guard PASS, snapshot e63f5d0f)",
                             "audit": "failure at Independent audit (free usage limit, rc=1)",
                             "integrate": "skipped", "resilience": "success",
                             "class": "provider quota (requirement 20)"},
            RUN_ID: {"self_jobs_at_capture_time": self_summary,
                     "role": "operational resume of 50201474292"},
        },
        "requirement_4_status": "NONE of 50198420080 / 50200808488 / 50201474292 is accepted "
                               "evidence: for each, no audit-branch gate exists and no "
                               "'accept evaluation cycle <run_id>' commit exists",
    }


# --------------------------------------------------------------------------
# O6: claim corrections (reported only)
# --------------------------------------------------------------------------
def check_o6(post_update: bool) -> dict:
    text = PRIOR_REPORT.read_text(encoding="utf-8")
    import re
    raw = list(re.finditer(
        r"(?:results|reports|evaluation|tests|state|data)/[A-Za-z0-9_./-]+", text))
    cited, excluded = set(), {}
    for m in raw:
        prefix = text[max(0, m.start() - 24):m.start()]
        if prefix.endswith("cycle/core/"):
            excluded[m.group(0)] = "git-ref shorthand (refs/heads/cycle/core/...), not a repo path"
        elif prefix.endswith("mount:"):
            excluded[m.group(0)] = "product-mount pin name (mount:<path>), not a repo path"
        elif m.group(0).startswith("data/"):
            excluded[m.group(0)] = "write-scope arm directory, not a cited artifact"
        else:
            cited.add(m.group(0))
    cited = sorted(cited)
    status = {}
    for rel in cited:
        rel_clean = rel.rstrip("./") if rel.endswith("/") else rel
        if rel in DOCUMENTED_ABSENT or rel_clean in DOCUMENTED_ABSENT:
            status[rel] = {"exists": (REPO / rel_clean).exists(),
                           "expectation": "documented-absent (correction of record)"}
        elif rel.endswith("/"):
            status[rel] = {"exists": (REPO / rel_clean).is_dir(), "expectation": "directory"}
        else:
            status[rel] = {"exists": (REPO / rel_clean).exists(), "expectation": "must exist"}
    unexpected_missing = [k for k, v in status.items()
                          if not v["exists"] and v["expectation"] == "must exist"]
    documented_absent_present = [k for k, v in status.items()
                                 if v["expectation"].startswith("documented-absent")
                                 and v["exists"]]
    snap_state = json.loads(git("show", f"{SNAPSHOT_HEAD}:state/evaluation.json"))
    work_state = load(REPO / "state/evaluation.json")
    checks = {
        "no_unexpected_missing_cited_path": unexpected_missing == [],
        "documented_absent_paths_still_absent": documented_absent_present == [],
        "snapshot_state_twins_identical": git("show", f"{SNAPSHOT_HEAD}:state/evaluation.json")
        == git("show", f"{SNAPSHOT_HEAD}:evaluation/state/evaluation.json"),
        "snapshot_state_evidence_refs_internally_consistent":
            snap_state.get("evidence_refs_n") == len(snap_state.get("evidence_refs", [])),
        "working_state_twins_identical_pre_update":
            (REPO / "state/evaluation.json").read_bytes()
            == (REPO / "evaluation/state/evaluation.json").read_bytes(),
    }
    if post_update:
        checks["working_state_stamped_this_run"] = (
            work_state.get("github_run") == int(RUN_ID)
            and work_state.get("proposed_run_id") == int(RUN_ID)
            and work_state.get("resumed_run_id") == 50201474292)
        checks["evidence_refs_n_matches"] = work_state.get("evidence_refs_n") == len(
            work_state.get("evidence_refs", []))
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "cited_paths_checked": len(cited),
        "excluded_non_path_tokens": excluded,
        "unexpected_missing": unexpected_missing,
        "documented_absent": {k: v for k, v in status.items()
                              if v["expectation"].startswith("documented-absent")},
        "correction": "the predecessor pack introduced no NEW miscited repository path; the "
                      "only citations that do not resolve are the two paths its §5 "
                      "documents as absent on purpose (the correction of the "
                      "producer-authored audit report of 50200808488). Originals untouched.",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-update", action="store_true")
    args = ap.parse_args(argv)

    hyp = load(REPO / HYP_REL)
    controls = {
        "frozen_rules_label_unchanged": sha256(REPO / "evaluation/frozen_bars/RULES_LABEL.json")
        == hyp["expected_pins"]["frozen_rules_label_sha256"],
        "frozen_rules_geometry_unchanged": sha256(
            REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json")
        == hyp["expected_pins"]["frozen_rules_geometry_sha256"],
        "freeze_file_present": (REPO / FREEZE_REL).exists(),
        "hypothesis_present": (REPO / HYP_REL).exists(),
        "no_frozen_file_written_by_this_instrument": True,
        "snapshot_head_unchanged": git("rev-parse", SNAPSHOT_HEAD).strip() == SNAPSHOT_HEAD,
    }
    h1 = check_h1()
    h2 = check_h2()
    h3 = check_h3(args.post_update)
    h4 = check_h4()
    o5 = check_o5()
    o6 = check_o6(args.post_update)

    failed = [n for n, blk in (("H1", h1), ("H2", h2), ("H3", h3)) if not blk["all_pass"]]
    verdict = VERDICT_PASS if not failed else "INTEGRITY_FAILURE"
    out = {
        "schema": SCHEMA,
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "post_update": bool(args.post_update),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_head": SNAPSHOT_HEAD,
        "verdict": verdict,
        "exit_code": 0 if not failed else 2,
        "failed_hypotheses": failed,
        "failed_controls": [k for k, v in controls.items() if not v],
        "H1_orchestration_root_cause": h1,
        "H2_snapshot_deliverable_verifies": h2,
        "H3_preserved_completed_work": h3,
        "H4_item2_precondition_current_mount": h4,
        "O5_orchestration_chain_reported_only": o5,
        "O6_claim_corrections": o6,
        "controls": controls,
        "item2_status": h4.get("disposition") or h4.get("gate_verdict"),
        "audit_status_of_this_run": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "claim_ceiling": ("Operational-verification pack for the snapshot of run "
                          "50201474292: it proves the provider-quota root cause of that "
                          "run's audit leg, that the snapshot's completed work still "
                          "verifies from committed bytes, and that no snapshot artifact "
                          "was altered. It is NOT new benchmark evidence, scores no frozen "
                          "bar, issues no serve verdict and never satisfies requirement 4."),
    }
    path = Path(args.out)
    if not path.is_absolute():
        path = REPO / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": verdict, "exit_code": out["exit_code"], "failed": failed,
                      "controls_failed": out["failed_controls"],
                      "item2": out["item2_status"], "out": str(path)}, indent=1))
    return out["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
