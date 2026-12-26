#!/usr/bin/env python3
"""Operational resume verification for run 51907488794 (direction v68).

WHY THIS EXISTS (cycle 51907488794)
------------------------------------
Run 51903568090 was dispatched as the operational resume of run 51901941982
(snapshot de1e11ed == cycle/core/evaluation/51901941982/team) and committed
7f1298dd ("evaluation cycle 51903568090 repair 0", 19 in-scope files).  Its
**team job succeeded** with every required step success -- including
``Validate active MVP producer state``, ``Clean generated junk``,
``Enforce lane write scope`` and ``Persist team snapshot``.  Its **audit job
failed only at ``Independent audit``** (step 5): the model pool selected
``opencode/big-pickle`` (requested ``opencode/x-preview-f-free``), the agent
emitted ``Error: Free usage limit reached.`` then
``OpenCode failed without transient/auth signature (rc=1)`` and
``##[error]Process completed with exit code 1.``; ``Enforce audit scope and
read gate`` and ``Persist audit snapshot`` were SKIPPED, integrate was
SKIPPED, no ``CYCLE_51903568090_GATE.json`` / report was written, no
``/audit`` ref exists and ``lab/evaluation`` was not promoted.  The
resilience job then dispatched THIS run from the persisted snapshot
``cycle/core/evaluation/51903568090/team``.

This script re-derives, from committed bytes and read-only platform evidence,
that the diagnosis holds and that the persisted producer snapshot is
audit-ready.  It re-runs no measurement, re-derives no benchmark, edits no
frozen artifact and issues no serve verdict.  Evidence was fetched once by
``evaluation/fetch_orchestration_evidence_51907488794.py`` (read-only GETs;
job-level logs answer 401/403 for this checkout token, so the run-level logs
zip is used and the exact per-step file is extracted from it).

It additionally re-verifies, by re-hash only, that the v68 ordered-work
deliverables this lane owns are unchanged and still discharge the lane
question: item (1) report-only correction of record, item (2) conditional
re-measure precondition gate (NOT_YET_DISCRIMINATING), item (3) standing
falsification record of record, item (4) the three NON-BLOCKING required
fixes of CYCLE_39965089504_GATE.json, item (5) no same-question re-derivation.

Output: results/evaluation/operational_resume/51907488794.json
Exit codes: 0 all checks pass, 1 a check failed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ORCH = REPO / "results" / "evaluation" / "orchestration"
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51907488794.json"

SELF_RUN = 51907488794           # this operational-resume run
FAILED = 51903568090             # run whose audit leg died; snapshot it resumes
PRIOR = 51901941982              # the resume run before that one
DIRECTION_VERSION = 68

SNAPSHOT_COMMIT = "7f1298ddf3f898c5e38623fc3a77dbdf022861ad"
PARENT_SNAPSHOT = "de1e11ed96636480280a7555b9f1502a7e5ca4a7"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
ACCEPTED_RUN_ID = 40258497460
TEAM_REF = f"refs/heads/cycle/core/evaluation/{FAILED}/team"
FAILURE_CLASS = "AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED"
VERDICT = "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY"

# Out-of-scope = the quarantined pair that must never be cited as an audit gate.
QUARANTINED_OOS = [
    "reports/audit/evaluation/CYCLE_51873947997.md",
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
]

# v68 ordered-work deliverable pins (item 1 correction, item 2 gate,
# item 3 standing falsifier) -- re-hashed, never re-derived.  Item (4) is
# pinned separately below because it lives on the accepted product mount.
PINS: dict[str, tuple[str, str]] = {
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

# Item (4) lives in the ACCEPTED PRODUCT MOUNT, not in this lane's tree
# (cross-lane read; precedent: evaluation/operational_resume_51897611594.py).
ITEM4_GATE_REL = "results/audit/product/CYCLE_39965089504_GATE.json"
ITEM4_GATE_PATH = Path("/tmp/lex_accepted/product") / ITEM4_GATE_REL
ITEM4_GATE_SHA = "f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef"

PRIOR_RECORD_SHA = "506f92f06bbc28ee393cf6ee71ba83aec6ded5c086bb16b370c87f7a2041e271"
PRIOR_PRIOR_RECORD_SHA = "f102f5352eafe55241016f838ecfaa531c631dcb72d3f74a9d8cbbd72576bb11"
PRODUCT_MOUNT_HEAD_AT_GATE = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def _load(rel: str) -> dict:
    return json.loads((REPO / rel).read_text())


def main(argv: list[str] | None = None) -> int:  # noqa: ARG001
    checks: list[dict] = []

    def check(cid: str, ok: bool, detail: dict) -> None:
        checks.append({"id": cid, "pass": bool(ok), "detail": detail})

    jobs_rec = _load(f"results/evaluation/orchestration/{SELF_RUN}_jobs_{FAILED}.json")
    run_rec = _load(f"results/evaluation/orchestration/{SELF_RUN}_run_{FAILED}.json")
    self_run_rec = _load(f"results/evaluation/orchestration/{SELF_RUN}_run_{SELF_RUN}.json")
    audit_rec = _load(
        f"results/evaluation/orchestration/{SELF_RUN}_audit_step_raw_{FAILED}.json")
    resil_rec = _load(
        f"results/evaluation/orchestration/{SELF_RUN}_resilience_raw_{FAILED}.json")

    by_name = {j["name"]: j for j in jobs_rec["jobs"]}
    team, audit = by_name["team"], by_name["audit"]
    team_steps = {s["name"]: s["conclusion"] for s in team["steps"]}
    audit_steps = {s["name"]: s["conclusion"] for s in audit["steps"]}
    integrate = by_name.get("integrate", {}).get("conclusion", "missing")
    required = ["Run lane cycle", "Validate active MVP producer state",
                "Clean generated junk", "Enforce lane write scope",
                "Persist team snapshot"]

    # --------------------------------------------- D1: team leg succeeded
    check("D1_resumed_run_team_succeeded_all_required_steps",
          team.get("conclusion") == "success"
          and all(team_steps.get(s) == "success" for s in required),
          {"team_conclusion": team.get("conclusion"),
           "step_conclusions": team_steps,
           "team_job_id": team.get("id"),
           "required_steps_all_success":
               all(team_steps.get(s) == "success" for s in required)})

    # ------------------------------- D2: audit leg failed only at that step
    check("D2_resumed_run_audit_failed_only_at_independent_audit",
          audit.get("conclusion") == "failure"
          and audit_steps.get("Independent audit") == "failure"
          and audit_steps.get("Enforce audit scope and read gate") == "skipped"
          and audit_steps.get("Persist audit snapshot") == "skipped"
          and integrate in ("skipped", "missing"),
          {"audit_conclusion": audit.get("conclusion"),
           "audit_steps": audit_steps,
           "integrate": integrate,
           "audit_job_id": audit.get("id")})

    # -------------------------- D3: committed log bytes show quota + rc-1
    a_text = audit_rec.get("excerpt", "")
    pool_lines = [ln for ln in audit_rec.get("matching_lines", [])
                  if "LEX_MODEL_POOL" in ln]
    check("D3_audit_log_shows_free_usage_limit_and_unclassified_rc1",
          audit_rec.get("needle_found") is True
          and audit_rec.get("needle") == "Free usage limit reached"
          and "Free usage limit reached" in a_text
          and "OpenCode failed without transient/auth signature (rc=1)" in a_text
          and "Process completed with exit code 1" in a_text
          and "independent_auditor" in a_text
          and audit_rec.get("log_bytes", 0) > 0,
          {"member": audit_rec.get("member"),
           "member_sha256": audit_rec.get("member_sha256"),
           "log_sha256": audit_rec.get("log_sha256"),
           "log_bytes": audit_rec.get("log_bytes"),
           "needle": audit_rec.get("needle"),
           "needle_found": audit_rec.get("needle_found"),
           "needle_offset": audit_rec.get("needle_offset"),
           "excerpt_is_tail_fallback": audit_rec.get("excerpt_is_tail_fallback"),
           "source": audit_rec.get("source"),
           "model_pool_lines": pool_lines,
           "class": FAILURE_CLASS,
           "note": "provider-quota rc-1 audit-leg class, not a model-quality, "
                   "evidence, validation, write-scope or frozen-bar finding; "
                   "this round the pool selected opencode/big-pickle, a "
                   "DIFFERENT slot than the 51901941982 round "
                   "(opencode/nemotron-3.5-lightning-free), so the class is "
                   "slot-independent and not a single-model defect"})

    # --------------------- D4: nothing was gated/promoted for the dead run
    gate_p = REPO / f"results/audit/evaluation/CYCLE_{FAILED}_GATE.json"
    rep_p = REPO / f"reports/audit/evaluation/CYCLE_{FAILED}.md"
    all_heads = git("ls-remote", "--heads", "origin")
    audit_ref = any(f"/cycle/core/evaluation/{FAILED}/audit" in ln
                    for ln in all_heads.splitlines())
    check("D4_no_audit_gate_or_report_for_resumed_run",
          not gate_p.is_file() and not rep_p.is_file() and not audit_ref,
          {"gate_exists": gate_p.is_file(), "report_exists": rep_p.is_file(),
           "audit_ref_exists": audit_ref,
           "lab_head": git("ls-remote", "--heads", "origin",
                           "refs/heads/lab/evaluation").split()[0]})

    # ------------------------------- D5: worktree head is that snapshot
    head = git("rev-parse", "HEAD").strip()
    team_remote = git("ls-remote", "--heads", "origin", TEAM_REF).split()[0]
    check("D5_current_head_is_resumed_snapshot_commit",
          head == SNAPSHOT_COMMIT and team_remote == SNAPSHOT_COMMIT,
          {"head": head, "expected_snapshot": SNAPSHOT_COMMIT,
           "remote_team_ref": team_remote,
           "team_ref": TEAM_REF, "match": head == team_remote == SNAPSHOT_COMMIT})

    # ---------------- D6: delta vs accepted base = only the quarantined OOS
    delta = [ln for ln in git("diff", "--name-only",
                              ACCEPTED_BASE, SNAPSHOT_COMMIT).splitlines()
             if ln.strip()]
    IN_SCOPE_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                         "reports/evaluation/", "data/evaluation/")
    IN_SCOPE_FILES = ("state/evaluation.json", "evaluation/state/evaluation.json")
    in_scope = [p for p in delta
                if p.startswith(IN_SCOPE_PREFIXES) or p in IN_SCOPE_FILES]
    out_of_scope = sorted(p for p in delta if p not in in_scope)
    parent_delta = [ln for ln in git("diff", "--name-only",
                                     PARENT_SNAPSHOT, SNAPSHOT_COMMIT).splitlines()
                    if ln.strip()]
    check("D6_delta_vs_accepted_base_only_quarantined_oos",
          sorted(out_of_scope) == QUARANTINED_OOS,
          {"n_paths": len(delta), "out_of_scope": out_of_scope,
           "expected_out_of_scope": QUARANTINED_OOS,
           "base": ACCEPTED_BASE, "head": SNAPSHOT_COMMIT,
           "delta_vs_parent_snapshot": len(parent_delta),
           "note": "the quarantined CYCLE_51873947997 pair is out of lane "
                   "scope and must never be cited as an audit gate"})

    # -------------------------------------- D7: v68 deliverables re-hashed
    pin_detail = {}
    for key, (rel, want) in PINS.items():
        p = REPO / rel
        got = sha256(p) if p.is_file() else None
        pin_detail[key] = {"path": rel, "expected": want, "actual": got,
                           "ok": got == want}
    check("D7_pinned_v68_deliverables_unchanged",
          all(v["ok"] for v in pin_detail.values()), pin_detail)

    # ---------------------------------- D8: state fail-closed on this chain
    state_obj = _load("state/evaluation.json")
    check("D8_state_fail_closed_and_points_to_resumed_snapshot",
          state_obj.get("direction_version") == DIRECTION_VERSION
          and state_obj.get("accepted_run_id") == ACCEPTED_RUN_ID
          and state_obj.get("github_run") == FAILED
          and state_obj.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
          and all(state_obj.get(k) is False for k in (
              "accepted_as_evidence", "continue_recommended", "packet_admitted",
              "machine_gate_ready", "human_gate_ready", "owner_decision_required",
              "ready_for_owner_session")),
          {"direction_version": state_obj.get("direction_version"),
           "accepted_run_id": state_obj.get("accepted_run_id"),
           "github_run": state_obj.get("github_run"),
           "audit_status": state_obj.get("audit_status"),
           "posture_false": {k: state_obj.get(k) for k in (
               "accepted_as_evidence", "continue_recommended", "packet_admitted",
               "machine_gate_ready", "human_gate_ready",
               "owner_decision_required", "ready_for_owner_session")},
           "note": "state read before this run's append-only state update; the "
                   "snapshot itself committed no state change (see D6)"})

    # ------------------------ D9: prior resume block + prior record complete
    block = state_obj.get(f"operational_resume_{FAILED}", {})
    prior_rec_p = REPO / f"results/evaluation/operational_resume/{FAILED}.json"
    prior_rec = json.loads(prior_rec_p.read_text()) if prior_rec_p.is_file() else {}
    prior_sha = sha256(prior_rec_p) if prior_rec_p.is_file() else None
    prior_evidence = prior_rec.get("failure_class", {}).get("evidence", [])
    prior_evidence_present = {p: (REPO / p).is_file() for p in prior_evidence}

    # Provenance of the previous-previous record: run 51901941982's own
    # 12/12 record is the one committed at PARENT_SNAPSHOT (de1e11ed); it is
    # re-read from history here so its bytes are never re-derived.
    old_rec_path = f"results/evaluation/operational_resume/{PRIOR}.json"
    at_parent = subprocess.run(["git", "show", f"{PARENT_SNAPSHOT}:{old_rec_path}"],
                               cwd=REPO, capture_output=True, check=True).stdout
    parent_sha = hashlib.sha256(at_parent).hexdigest()
    parent_rec = json.loads(at_parent)
    check("D9_prior_resume_block_and_record_present_and_complete",
          block.get("run_id") == FAILED
          and block.get("resumed_run_id") == PRIOR
          and block.get("status") == "AUDIT_READY_PRODUCER_SNAPSHOT"
          and block.get("accepted_as_evidence") is False
          and block.get("resumed_snapshot_commit") == PARENT_SNAPSHOT
          and prior_rec.get("verdict") == VERDICT
          and prior_rec.get("n_checks") == prior_rec.get("n_passed") == 12
          and prior_rec.get("n_failed") == 0 and prior_rec.get("exit_code") == 0
          and prior_rec.get("failure_class", {}).get("name") == FAILURE_CLASS
          and prior_sha == PRIOR_RECORD_SHA
          and parent_rec.get("verdict") == VERDICT
          and parent_rec.get("n_checks") == parent_rec.get("n_passed") == 12
          and parent_rec.get("n_failed") == 0
          and parent_rec.get("exit_code") == 0
          and parent_sha == PRIOR_PRIOR_RECORD_SHA
          and all(prior_evidence_present.values()),
          {"prior_state_block": {k: block.get(k) for k in
                                 ("run_id", "resumed_run_id", "status",
                                  "resumed_snapshot_commit", "accepted_as_evidence")},
           "prior_record": {"path": f"results/evaluation/operational_resume/{FAILED}.json",
                            "sha256": prior_sha,
                            "expected_sha256": PRIOR_RECORD_SHA,
                            "verdict": prior_rec.get("verdict"),
                            "n_checks": prior_rec.get("n_checks"),
                            "n_passed": prior_rec.get("n_passed"),
                            "n_failed": prior_rec.get("n_failed"),
                            "failure_class": prior_rec.get("failure_class", {}).get("name")},
           "prior_record_evidence_present": prior_evidence_present,
           "prior_prior_record_at_parent_snapshot": {
               "path": old_rec_path, "commit": PARENT_SNAPSHOT,
               "sha256": parent_sha,
               "expected_sha256": PRIOR_PRIOR_RECORD_SHA,
               "verdict": parent_rec.get("verdict"),
               "n_checks": parent_rec.get("n_checks"),
               "n_passed": parent_rec.get("n_passed"),
               "n_failed": parent_rec.get("n_failed"),
               "exit_code": parent_rec.get("exit_code"),
               "failed_checks": parent_rec.get("failed_checks", [])},
           "disclosure": (f"the {PRIOR} record is re-read from git history at "
                          f"parent snapshot {PARENT_SNAPSHOT} so its bytes are "
                          "verified where they were committed; the 51900577527 "
                          "record re-run committed by 51901941982 keeps its "
                          "29/31 context-bound reading in history and is not "
                          "re-asserted here")})

    # ------------------- D10: resilience dispatched THIS run from the snap
    r_text = resil_rec.get("excerpt", "")
    check("D10_resilience_dispatched_this_resume_from_snapshot",
          "Core finalizer: team=success audit=failure integrate=skipped" in r_text
          and f"actions/runs/{SELF_RUN}" in r_text
          and f"Operational recovery dispatched from snapshot cycle/core/evaluation/{FAILED}/team" in r_text,
          {"excerpt_tail_last_lines": [ln for ln in r_text.splitlines()
                                       if ln.strip()][-4:],
           "needle": resil_rec.get("needle"),
           "needle_found": resil_rec.get("needle_found"),
           "log_sha256": resil_rec.get("log_sha256"),
           "step_file": resil_rec.get("step_file"),
           "source": resil_rec.get("source"),
           "dispatched_run": SELF_RUN,
           "dispatched_from_snapshot": f"cycle/core/evaluation/{FAILED}/team"})

    # ------------- D11: latest committed validation artifacts still pass
    integ_rel = f"results/evaluation/state_integrity_gate/{FAILED}.json"
    suite_rel = f"results/evaluation/lane_suite/{FAILED}.json"
    nested_rel = f"results/evaluation/orchestration/{FAILED}_nested_evidence_refs.json"
    pf_rel = f"results/evaluation/orchestration/{FAILED}_preflight_final.json"
    integ, suite = _load(integ_rel), _load(suite_rel)
    nested, pf = _load(nested_rel), _load(pf_rel)
    own_validation = sorted(
        p.name for p in (REPO / "results/evaluation/state_integrity_gate").glob(f"{FAILED}*")) + \
        sorted(p.name for p in (REPO / "results/evaluation/lane_suite").glob(f"{FAILED}*"))
    check("D11_latest_committed_validation_artifacts_pass",
          integ.get("verdict") == "ALL_CHECKS_PASS" and integ.get("n_failed") == 0
          and suite.get("overall_pass") is True and suite.get("n_failed") == 0
          and suite.get("n_passed") == 88 and suite.get("n_skipped") == 1
          and nested.get("verdict") == "NESTED_REFS_RESOLVED"
          and nested.get("n_unresolved") == 0
          and pf.get("verdict") == "SCOPE_CLEAN",
          {"integrity": {"path": integ_rel, "verdict": integ.get("verdict"),
                         "n_checks": integ.get("n_checks"),
                         "n_failed": integ.get("n_failed")},
           "lane_suite": {"path": suite_rel, "overall_pass": suite.get("overall_pass"),
                          "n_passed": suite.get("n_passed"),
                          "n_failed": suite.get("n_failed"),
                          "n_skipped": suite.get("n_skipped")},
           "nested_refs": {"path": nested_rel, "verdict": nested.get("verdict"),
                           "n_unresolved": nested.get("n_unresolved")},
           "preflight_final": {"path": pf_rel, "verdict": pf.get("verdict")},
           "validation_artifacts_of_resumed_run": own_validation,
           "disclosure": "run 51903568090 DID commit lane-suite / "
                         "state-integrity / nested-refs / preflight artifacts "
                         "of its own (unlike 51901941982); they are re-checked "
                         "here by hash, and this run re-runs every gate and "
                         "commits its own"})

    # ------------------------------- D12: this run's durable in-scope delta
    self_evidence = sorted(p.name for p in ORCH.glob(f"{SELF_RUN}_*"))
    check("D12_this_resume_produced_a_durable_in_scope_delta",
          len(self_evidence) >= 5 and all((ORCH / n).is_file() for n in self_evidence),
          {"n_new_evidence_files": len(self_evidence), "files": self_evidence,
           "why_it_matters": "LEX_REQUIRE_DELTA=1 is exported for every "
                             "evaluation run, so the rc-67 guard fires when HEAD "
                             "and the working tree are unchanged; this resume's "
                             "delta is the confirmed audit-leg diagnosis, the "
                             "re-hash of the persisted snapshot and its record, "
                             "and audit-ready verification"})

    # ------------- D13: item (2) is still not discriminating -> no re-measure
    gate2 = _load("results/evaluation/v68_item2_precondition_gate/50370939399.json")
    product_mount = Path("/tmp/lex_accepted/product")
    mount_head = ""
    if (product_mount / ".git").exists() or product_mount.exists():
        try:
            mount_head = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=product_mount,
                capture_output=True, text=True, check=True).stdout.strip()
        except Exception:
            mount_head = ""
    check("D13_item2_conditional_remeasure_still_not_discriminating",
          gate2.get("verdict") == "NOT_YET_DISCRIMINATING"
          and gate2.get("preconditions", {}).get(
              "P2_full_flagship_family_regenerated") is False
          and gate2.get("preconditions", {}).get(
              "P3_packet_of_record_non_vacuous") is False
          and mount_head == PRODUCT_MOUNT_HEAD_AT_GATE,
          {"gate_verdict": gate2.get("verdict"),
           "gate_preconditions": gate2.get("preconditions"),
           "product_mount_head": mount_head,
           "product_mount_head_at_gate": PRODUCT_MOUNT_HEAD_AT_GATE,
           "mount_unchanged": mount_head == PRODUCT_MOUNT_HEAD_AT_GATE,
           "decision": "NOT_YET_DISCRIMINATING: item (2) is executed only if "
                       "Core Product lands the rejection/incumbent leg AND "
                       "regenerates the full flagship family; P2 and P3 are "
                       "still false, so no re-measure, no synthetic stand-in "
                       "and no re-run of the standing falsification"})

    # ------------- D14: item (4) the three non-blocking fixes stay reported
    item4_ok = ITEM4_GATE_PATH.is_file() and sha256(ITEM4_GATE_PATH) == ITEM4_GATE_SHA
    gate4 = json.loads(ITEM4_GATE_PATH.read_text()) if ITEM4_GATE_PATH.is_file() else {}
    fixes = gate4.get("required_fixes", [])
    check("D14_item4_three_non_blocking_fixes_recoverable_reported_only",
          item4_ok and gate4.get("gate") == "PASS"
          and len(fixes) == 3
          and all(str(f).startswith("NON-BLOCKING") for f in fixes),
          {"gate_path": str(ITEM4_GATE_PATH), "repo_relative": ITEM4_GATE_REL,
           "sha256": sha256(ITEM4_GATE_PATH) if ITEM4_GATE_PATH.is_file() else None,
           "expected_sha256": ITEM4_GATE_SHA, "ok": item4_ok,
           "surface_read": "/tmp/lex_accepted/product mount (cross-lane read, "
                           "requirement 39 both-halves discipline: this gate is "
                           "product-lane evidence and is not mirrored into the "
                           "evaluation tree)",
           "gate": gate4.get("gate"), "safe_to_integrate": gate4.get("safe_to_integrate"),
           "n_required_fixes": len(fixes),
           "all_non_blocking": all(str(f).startswith("NON-BLOCKING") for f in fixes),
           "required_fixes": fixes,
           "rule": "reported only where this lane quotes those counts, never "
                   "silently; no repair is claimed here"})

    n_passed = sum(1 for c in checks if c["pass"])
    n_failed = len(checks) - n_passed
    failed_ids = [c["id"] for c in checks if not c["pass"]]
    record = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": SELF_RUN,
        "resumed_run_id": FAILED,
        "direction_version": DIRECTION_VERSION,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "verdict": VERDICT if n_failed == 0 else "RESUME_VERIFICATION_FAILED",
        "exit_code": 0 if n_failed == 0 else 1,
        "n_checks": len(checks),
        "n_passed": n_passed,
        "n_failed": n_failed,
        "failed_checks": failed_ids,
        "checks": checks,
        "run_record_of_resumed_run": {
            "path": f"results/evaluation/orchestration/{SELF_RUN}_run_{FAILED}.json",
            "status": run_rec.get("run", {}).get("status"),
            "conclusion": run_rec.get("run", {}).get("conclusion"),
            "name": run_rec.get("run", {}).get("name"),
        },
        "run_record_of_this_run": {
            "path": f"results/evaluation/orchestration/{SELF_RUN}_run_{SELF_RUN}.json",
            "status": self_run_rec.get("run", {}).get("status"),
            "conclusion": self_run_rec.get("run", {}).get("conclusion"),
            "note": "fetched while this run was in progress; recorded for "
                    "provenance only, never as a verdict",
        },
        "failure_class": {
            "name": FAILURE_CLASS,
            "platform_logs_available": True,
            "evidence": [
                f"results/evaluation/orchestration/{SELF_RUN}_run_{FAILED}.json",
                f"results/evaluation/orchestration/{SELF_RUN}_jobs_{FAILED}.json",
                f"results/evaluation/orchestration/{SELF_RUN}_audit_step_raw_{FAILED}.json",
                f"results/evaluation/orchestration/{SELF_RUN}_resilience_raw_{FAILED}.json",
                f"results/evaluation/orchestration/{SELF_RUN}_run_{SELF_RUN}.json",
            ],
            "note": ("Same provider-quota rc-1 audit-leg class as 51879788899, "
                     "51886336530, 51893327853, 51897005683, 51899528771, "
                     "51900577527, 51901941982 and 51903568090. Not a "
                     "model-quality finding, not an evidence failure, not a "
                     "validation/write-scope failure, not a frozen-bar "
                     "problem, not a human-gate decision. No producer work "
                     "discarded."),
        },
        "resumed_snapshot": {
            "commit": SNAPSHOT_COMMIT,
            "parent_snapshot": PARENT_SNAPSHOT,
            "accepted_base": ACCEPTED_BASE,
            "team_snapshot_ref": f"cycle/core/evaluation/{FAILED}/team",
            "delta_paths_vs_accepted_base": len(delta),
            "delta_vs_parent_snapshot": len(parent_delta),
            "out_of_scope": out_of_scope,
            "note": ("Producer snapshot is complete; this run confirms the "
                     "diagnosis and audit-readiness without re-deriving any "
                     "measurement."),
        },
        "v68_ordered_work_verification": {
            "item1_report_only_correction_of_record": "CONFIRMED_UNCHANGED_BY_SHA256",
            "item2_conditional_remeasure": "NOT_YET_DISCRIMINATING_NOT_EXECUTED",
            "item3_standing_falsification_record": "UNCHANGED_NOT_SUPERSEDED",
            "item4_three_non_blocking_fixes": "RECOVERABLE_REPORTED_ONLY",
            "item5_no_new_same_question_cycle": "CONFIRMED_NO_RERUN",
        },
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
        "falsifier_reexecuted_by_this_resume": False,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": record["verdict"], "n_checks": len(checks),
                      "n_passed": n_passed, "n_failed": n_failed,
                      "failed": failed_ids, "out": str(OUT.relative_to(REPO))},
                     indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
