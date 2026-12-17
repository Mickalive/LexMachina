#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50162312530.

Resumes the persisted producer snapshot of run 50158548544 (team ref
1418670e, cycle 50158548544 deliverable / operational resume of 50157230929)
WITHOUT restarting or overwriting it. Under the hypothesis frozen before
execution in evaluation/OPERATIONAL_RESUME_50162312530_HYPOTHESIS_V1.json:

  H1  snapshot git facts for 50158548544: durable delta WAS persisted
      (team ref == 1418670e, snapshot subject names the run, snapshot state
      stamps proposed_run_id/github_run 50158548544), origin/lab/evaluation
      unmoved at 84ad0cee, no audit ref. The snapshot state is read from the
      committed tree of SNAPSHOT_HEAD, never from the working tree, so the
      check stays valid after this run's own state update.
  H2  50158548544 pack integrity (verdict/controls, replication, freeze pins,
      report sha claims and reused-test totals, prior per-file identity,
      disclosure clobber restore, post-update recheck and state integrity).
  H3  both state files: mandatory fields, refs resolve, counts, posture.
  H4  v68 item-(2) precondition triple P1/P2/P3 recomputed on the CURRENT
      product mount under frozen definitions (cycle 48875118218), reusing its
      accepted instrument helpers; compared by value with 50158548544's H4.
      Skipped (recorded, never a pass) when the mount is absent, e.g. in the
      audit job.
  O5  orchestration evidence (reported, never verdict-bearing): the public
      GitHub API captures under results/evaluation/orchestration/
      50162312530_github_api show the 50158548544 TEAM job succeeded and the
      AUDIT job failed inside the "Independent audit" agent step (exit 1,
      annotation 'Process completed with exit code 1.') before any gate was
      written; the gate reader and audit persist steps were skipped and
      integrate never ran. The same audit-step failure is present for
      50157230929 and for a product-lane control run; every core-lane run in
      the captured window concluded failure. Job logs are NOT retrievable
      unauthenticated (HTTP 403), so the exact provider error is not asserted.

It does NOT re-run the standing falsification, the content bench, the D2
profile, d2_path_scope_probe or any universal-174k benchmark. The instrument
makes no HTTP call: O5 reads committed capture files; the only network call
is the git ls-remote diagnostic used when a local ref is absent (excluded
from controls).

Exit codes: 0 measured; 2 integrity failure.
"""
from __future__ import annotations

import argparse
import base64
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation import v68_item2_precondition_gate as G  # noqa: E402

RUN_ID = "50162312530"
RESUMED = "50158548544"
SNAPSHOT_HEAD = "1418670eea7bfb20d8c60c6633d814defcae7cb8"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50162312530_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50162312530_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50162312530.py"
RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50162312530.py"

# 50158548544 pack under verification (immutable, never overwritten)
P_VERIF_REL = "results/evaluation/operational_resume_50158548544/verification.json"
P_REPL_REL = "results/evaluation/operational_resume_50158548544/verification_replication.json"
P_POSTCHECK_REL = ("results/evaluation/operational_resume_50158548544/"
                   "verification_post_update_recheck.json")
P_STATEINT_REL = ("results/evaluation/operational_resume_50158548544/"
                  "state_integrity_post_update.json")
P_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50158548544_FREEZE_V1.json"
P_HYP_REL = "evaluation/OPERATIONAL_RESUME_50158548544_HYPOTHESIS_V1.json"
P_INSTRUMENT_REL = "evaluation/operational_resume_50158548544.py"
P_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50158548544.py"
P_TEST_REL = "tests/evaluation/test_operational_resume_50158548544.py"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50158548544_AUDIT_READY.md"
P_REUSED_REL = "results/evaluation/orchestration/50158548544_reused_tests_multiling_prov.json"
P_PRIOR_VERIF_REL = "results/evaluation/operational_resume_50157230929/verification.json"
P_488_RESULT_REL = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
P_PRIOR_MANIFEST_REL = "results/evaluation/orchestration/50158548544_github_api/MANIFEST.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"

API_DIR_REL = "results/evaluation/orchestration/50162312530_github_api"
MOUNT = G.MOUNT


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str | None:
    return G.sha256_file(p)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=30)
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None


def git_show_json(rev: str, rel: str) -> dict | None:
    try:
        p = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, text=True, timeout=30)
        return json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else None
    except Exception:
        return None


def ls_remote_diagnostic() -> dict:
    """Diagnostic only (excluded from controls): remote refs for the resumed run."""
    refs = [f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
            f"refs/heads/cycle/core/evaluation/{RESUMED}/audit",
            "refs/heads/lab/evaluation"]
    out: dict = {"attempted": True, "refs": {}}
    try:
        p = subprocess.run(["git", "-C", str(REPO), "ls-remote", "origin", *refs],
                           capture_output=True, text=True, timeout=60)
        out["returncode"] = p.returncode
        for line in (p.stdout or "").splitlines():
            parts = line.split()
            if len(parts) == 2:
                out["refs"][parts[1]] = parts[0]
    except Exception as exc:  # recorded, never a control failure
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


# --------------------------------------------------------------------------- #
# H1
# --------------------------------------------------------------------------- #
def h1_snapshot_facts() -> dict:
    subject = git("show", "-s", "--format=%s", SNAPSHOT_HEAD)
    log_msgs = git("log", "--format=%s", "-200", SNAPSHOT_HEAD) or ""
    lab_eval = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    ref_sources = {"lab_evaluation": "local" if lab_eval else "ls-remote",
                   "team": "local" if team_ref else "ls-remote",
                   "audit": "local" if audit_ref else "ls-remote"}
    remote = {}
    if lab_eval is None or team_ref is None or audit_ref is None:
        remote = ls_remote_diagnostic()["refs"]
        if lab_eval is None:
            lab_eval = remote.get("refs/heads/lab/evaluation")
        if team_ref is None:
            team_ref = remote.get(f"refs/heads/cycle/core/evaluation/{RESUMED}/team")
    remote_audit_present = (audit_ref is not None
                            or f"refs/heads/cycle/core/evaluation/{RESUMED}/audit" in remote)
    state = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json") or {}
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head_1418670e": team_ref == SNAPSHOT_HEAD,
        "snapshot_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab_eval == PREDECESSOR_HEAD,
        "no_local_audit_ref": audit_ref is None,
        "no_remote_audit_ref": remote_audit_present is False,
        "snapshot_state_stamps_resumed_run": state.get("proposed_run_id") == int(RESUMED)
        and state.get("github_run") == int(RESUMED),
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "snapshot_head": SNAPSHOT_HEAD, "snapshot_subject": subject,
        "origin_lab_evaluation_ref": lab_eval,
        "origin_team_snapshot_ref": team_ref,
        "origin_audit_ref_local": audit_ref,
        "remote_audit_ref_present": remote_audit_present,
        "ref_sources": ref_sources,
        "any_commit_subject_mentions_resumed_run_in_log200": RESUMED in log_msgs,
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "durable_delta_persisted": bool(team_ref == SNAPSHOT_HEAD and RESUMED in (subject or "")),
        "promotion_landed": bool(lab_eval == SNAPSHOT_HEAD),
    }


# --------------------------------------------------------------------------- #
# H2
# --------------------------------------------------------------------------- #
def h2_pack_integrity() -> dict:
    ver_path = REPO / P_VERIF_REL
    ver = load_json(ver_path) if ver_path.is_file() else {}
    repl = load_json(REPO / P_REPL_REL) if (REPO / P_REPL_REL).is_file() else {}
    postcheck = load_json(REPO / P_POSTCHECK_REL) if (REPO / P_POSTCHECK_REL).is_file() else {}
    freeze = load_json(REPO / P_FREEZE_REL) if (REPO / P_FREEZE_REL).is_file() else {}
    report_text = ((REPO / P_REPORT_REL).read_text(encoding="utf-8")
                   if (REPO / P_REPORT_REL).is_file() else "")
    m = re.search(r"verification\.json`?\s*\(sha256 `([0-9a-f]{8})…`", report_text)
    claimed_prefix = m.group(1) if m else None
    controls = ver.get("controls") or {}
    v2 = {k: v for k, v in ver.items() if k not in ("generated_at_utc", "elapsed_s")}
    r2 = {k: v for k, v in repl.items() if k not in ("generated_at_utc", "elapsed_s")}
    reused = load_json(REPO / P_REUSED_REL) if (REPO / P_REUSED_REL).is_file() else {}
    totals = reused.get("totals") or {}
    ml_totals = reused.get("multilingual_provenance_totals") or {}
    rc_totals = reused.get("resume_contract_totals") or {}
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    prior_ver_path = REPO / P_PRIOR_VERIF_REL
    restore = reused.get("disclosure_clobber_restore") or {}
    hist_path = REPO / "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json"
    sha_claims = {
        "freeze": ("31a26509", P_FREEZE_REL),
        "instrument": ("1dda184e", P_INSTRUMENT_REL),
        "hypothesis": ("d91b5e1e", P_HYP_REL),
        "contract_test": ("36ee249b", P_TEST_REL),
    }
    sha_claim_checks = {}
    for name, (prefix, rel) in sha_claims.items():
        p = REPO / rel
        sha_claim_checks[name] = bool(prefix in report_text and p.is_file()
                                      and sha(p).startswith(prefix))
    checks = {
        "verdict_snapshot_50157230929_verified_audit_ready":
            ver.get("verdict") == "SNAPSHOT_50157230929_VERIFIED_AUDIT_READY",
        "exit_code_0": ver.get("exit_code") == 0,
        "controls_all_true": bool(controls) and all(v.get("holds") is True for v in controls.values()),
        "failed_controls_empty": ver.get("failed_controls") == [],
        "replication_identical_excl_ts_elapsed": bool(ver) and v2 == r2,
        "freeze_hypothesis_pin_matches": (freeze.get("hypothesis") or {}).get("sha256")
            == sha(REPO / P_HYP_REL),
        "freeze_instrument_pin_matches": (freeze.get("instrument") or {}).get("sha256")
            == sha(REPO / P_INSTRUMENT_REL),
        "freeze_test_pin_matches": (freeze.get("test") or {}).get("sha256")
            == sha(REPO / P_TEST_REL),
        "freeze_runner_pin_matches": (freeze.get("runner") or {}).get("sha256")
            == sha(REPO / P_RUNNER_REL),
        "freeze_manifest_pin_matches": freeze.get("orchestration_evidence_manifest_sha256")
            == sha(REPO / P_PRIOR_MANIFEST_REL),
        "report_verification_sha_prefix_matches": bool(
            claimed_prefix and ver_path.is_file() and sha(ver_path).startswith(claimed_prefix)),
        "report_freeze_instrument_hypothesis_test_sha_prefixes_match":
            all(sha_claim_checks.values()),
        "report_reused_artifact_sha_prefix_matches": bool(
            "0fe23169" in report_text and sha(REPO / P_REUSED_REL).startswith("0fe23169")),
        "report_post_update_recheck_sha_prefix_matches": bool(
            "57b631a6" in report_text and sha(REPO / P_POSTCHECK_REL).startswith("57b631a6")),
        "report_48875118218_digest_matches": bool(
            "3aa902ae" in report_text and (REPO / P_488_RESULT_REL).is_file()
            and sha(REPO / P_488_RESULT_REL).startswith("3aa902ae")),
        "report_prior_verification_sha_prefix_matches": bool(
            "ab0ab1fe" in report_text and prior_ver_path.is_file()
            and sha(prior_ver_path).startswith("ab0ab1fe")),
        "reused_totals_match_report_claim": (
            totals.get("n_passed") == 57 and totals.get("n_failed") == 2
            and totals.get("n_unsupported") == 4
            and ml_totals.get("n_passed") == 43 and ml_totals.get("n_failed") == 1
            and ml_totals.get("n_unsupported") == 4
            and rc_totals.get("n_passed") == 14 and rc_totals.get("n_failed") == 1
            and rc_totals.get("n_unsupported") == 0
            and "43 passed / 1 failed / 4 unsupported" in report_text
            and "14 passed / 1 failed" in report_text),
        "prior_per_file_all_match": reused.get("prior_50157230929_per_file_all_match") is True,
        "disclosure_restore_to_committed_bytes": bool(
            restore.get("restored_to_committed_bytes") is True
            and restore.get("committed_sha256") == restore.get("restored_sha256")
            and hist_path.is_file()
            and sha(hist_path) == restore.get("committed_sha256")),
        "post_update_recheck_passes": bool(
            postcheck.get("verdict") == ver.get("verdict")
            and postcheck.get("exit_code") == 0
            and (postcheck.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (postcheck.get("H2_pack_integrity") or {}).get("all_pass") is True
            and (postcheck.get("H3_state_integrity") or {}).get("all_pass") is True),
        "post_update_state_integrity_all_pass": stateint.get("all_pass") is True,
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "verification_sha256": sha(ver_path),
        "report_claimed_sha256_prefix": claimed_prefix,
        "replication_sha256": sha(REPO / P_REPL_REL),
        "post_update_recheck_sha256": sha(REPO / P_POSTCHECK_REL),
        "replication_identical_excl_ts_elapsed": v2 == r2,
        "reused_totals_recorded": totals,
        "reused_group_totals_recorded": {"multiling_prov": ml_totals,
                                         "resume_contract": rc_totals},
        "report_sha_claims": sha_claim_checks,
        "prior_verdict": ver.get("verdict"),
        "prior_H4_preconditions": (ver.get("H4_precondition_on_current_mount") or {}).get("preconditions"),
        "prior_H4_mount_head": (ver.get("H4_precondition_on_current_mount") or {}).get("mount_head"),
        "prior_H4_item2_disposition": (ver.get("H4_precondition_on_current_mount") or {}).get("item2_disposition"),
    }


# --------------------------------------------------------------------------- #
# H3
# --------------------------------------------------------------------------- #
def h3_state_integrity() -> dict:
    mandatory = ["lane", "direction_version", "evidence_tier", "cycle_status",
                 "continue_recommended", "accepted_run_id", "evidence_refs",
                 "next_recommendation"]
    posture_keys = ["packet_admitted", "machine_gate_ready", "human_gate_ready",
                    "owner_decision_required", "ready_for_owner_session"]
    out, all_pass = {}, True
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = load_json(REPO / rel)
        refs = d.get("evidence_refs") or []
        missing = [r for r in refs if not (REPO / r).is_file()]
        checks = {
            "parses_and_mandatory_fields_present": all(k in d for k in mandatory),
            "direction_version_68": d.get("direction_version") == 68,
            "lane_evaluation": d.get("lane") == "evaluation",
            "cycle_status_not_initialized": d.get("cycle_status") not in (None, "INITIALIZED"),
            "evidence_refs_n_matches_len": d.get("evidence_refs_n") == len(refs),
            "all_evidence_refs_resolve_to_files": missing == [],
            "no_duplicate_evidence_refs": len(refs) == len(set(refs)),
            "posture_flags_false": all(d.get(k) is False for k in posture_keys if k in d),
        }
        ok = all(checks.values())
        all_pass = all_pass and ok
        out[rel] = {
            "checks": checks, "all_pass": ok, "n_evidence_refs": len(refs),
            "missing_refs": missing[:20], "evidence_tier": d.get("evidence_tier"),
            "cycle_status": d.get("cycle_status"),
            "continue_recommended": d.get("continue_recommended"),
            "accepted_run_id": d.get("accepted_run_id"),
            "proposed_run_id": d.get("proposed_run_id"),
            "posture": {k: d.get(k) for k in posture_keys if k in d},
        }
    return {"files": out, "all_pass": all_pass}


# --------------------------------------------------------------------------- #
# H4
# --------------------------------------------------------------------------- #
def h4_precondition_now(hyp488: dict, h2: dict) -> dict:
    if not MOUNT.is_dir():
        return {"skipped": True, "reason": f"product mount absent: {MOUNT}",
                "mount": str(MOUNT), "preconditions": None,
                "item2_disposition": "NOT_MEASURED_MOUNT_ABSENT",
                "agrees_with_50158548544_H4": None,
                "mount_head_agrees_with_50158548544_H4": None}
    family, family_source = G.load_accepted_family()
    frozen_roles: dict[str, int] = {}
    for role in family.values():
        frozen_roles[role] = frozen_roles.get(role, 0) + 1
    member_checks, members_ok = [], True
    for rel, expected in hyp488["frozen_family_FROZEN"]["members_sha256_FROZEN"].items():
        actual = G.sha256_file(MOUNT / rel)
        ok = actual == expected
        members_ok = members_ok and ok
        member_checks.append({"input": rel, "expected": expected, "actual": actual, "match": ok})
    inventory = G.post_repair_inventory()
    post_roles: dict[str, int] = {}
    for row in inventory:
        post_roles[row["role"]] = post_roles.get(row["role"], 0) + 1
    relation = G.multiset_relation(frozen_roles, post_roles)
    leg = G.leg_markers(hyp488)
    packet = G.packet_leg(hyp488)
    lang = G.language_ledger(family)
    product_state = load_json(MOUNT / "state/product.json")
    p1, p2, p3 = leg["landed"], relation["superset"], packet["non_vacuous"]
    preconditions = {"P1_rejection_incumbent_leg_landed": p1,
                     "P2_full_flagship_family_regenerated": p2,
                     "P3_packet_of_record_non_vacuous": p3}
    mount_head = G.git_head(MOUNT)
    return {
        "skipped": False,
        "frozen_family_member_pins_all_match_on_mount": members_ok,
        "mount_head": mount_head,
        "mount_head_matches_recorded_50158548544": mount_head == h2.get("prior_H4_mount_head"),
        "mount_accepted_cycle_pointer": product_state.get("accepted_run_id"),
        "mount_accepted_commit_pointer": product_state.get("accepted_commit"),
        "mount_state_sha256": G.sha256_file(MOUNT / "state/product.json"),
        "family_source": {"instrument": G.ACCEPTED_INSTRUMENT_REL,
                          "sha256": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL),
                          **family_source, "roles": frozen_roles},
        "post_repair_inventory": {"n_bundles": len(inventory), "roles": post_roles},
        "set_relation": relation, "leg_markers": leg, "packet_of_record": packet,
        "language_ledger_reported_only": lang,
        "preconditions": preconditions,
        "item2_disposition": "EXECUTE_ITEM2" if (p1 and p2 and p3) else "NOT_YET_DISCRIMINATING",
        "agrees_with_50158548544_H4": preconditions == h2.get("prior_H4_preconditions"),
        "mount_head_agrees_with_50158548544_H4": mount_head == h2.get("prior_H4_mount_head"),
    }


# --------------------------------------------------------------------------- #
# O5 - orchestration evidence (reported, never verdict-bearing)
# --------------------------------------------------------------------------- #
def _api(name: str) -> dict | None:
    p = REPO / API_DIR_REL / name
    return load_json(p) if p.is_file() else None


def _job(jobs: dict, name: str) -> dict:
    for j in (jobs or {}).get("jobs", []):
        if j.get("name") == name:
            return j
    return {}


def _step_names(job: dict, conclusion: str) -> list[str]:
    return [s.get("name") for s in job.get("steps", []) if s.get("conclusion") == conclusion]


def _signature(run_id: str) -> dict:
    run = _api(f"run_{run_id}.json") or {}
    jobs = _api(f"jobs_{run_id}.json") or {}
    audit = _job(jobs, "audit")
    return {
        "run_conclusion": run.get("conclusion"),
        "team_conclusion": _job(jobs, "team").get("conclusion"),
        "audit_conclusion": audit.get("conclusion"),
        "audit_failed_steps": _step_names(audit, "failure"),
        "audit_skipped_steps": _step_names(audit, "skipped"),
        "integrate_conclusion": _job(jobs, "integrate").get("conclusion"),
        "resilience_conclusion": _job(jobs, "resilience").get("conclusion"),
    }


def _http(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    return p.read_text(encoding="utf-8").strip() if p.is_file() else None


def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {}
    for name, meta in (manifest.get("files") or {}).items():
        pin_checks[name] = sha(REPO / API_DIR_REL / name) == meta.get("sha256")
    primary = _signature(RESUMED)
    prior = _signature("50157230929")
    product = _signature("50155721607")
    same = lambda s: (s["run_conclusion"] == "failure" and s["team_conclusion"] == "success"
                      and s["audit_conclusion"] == "failure"
                      and s["audit_failed_steps"] == ["Independent audit"]
                      and "Enforce audit scope and read gate" in s["audit_skipped_steps"]
                      and "Persist audit snapshot" in s["audit_skipped_steps"]
                      and s["integrate_conclusion"] == "skipped"
                      and s["resilience_conclusion"] == "success")
    logs_http = _http(f"run_{RESUMED}_logs.http")
    annotations = _api(f"annotations_audit_{RESUMED}.json") or []
    ann_messages = [a.get("message") for a in annotations]
    annotation_exit_1 = any(
        a.get("message") == "Process completed with exit code 1."
        and a.get("annotation_level") == "failure" for a in annotations)
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "run_50158548544_concluded_failure": primary["run_conclusion"] == "failure",
        "run_50158548544_team_job_succeeded": primary["team_conclusion"] == "success",
        "run_50158548544_audit_job_failed": primary["audit_conclusion"] == "failure",
        "run_50158548544_audit_failed_at_independent_audit_step":
            primary["audit_failed_steps"] == ["Independent audit"],
        "run_50158548544_gate_reader_skipped":
            "Enforce audit scope and read gate" in primary["audit_skipped_steps"],
        "run_50158548544_audit_persist_skipped":
            "Persist audit snapshot" in primary["audit_skipped_steps"],
        "run_50158548544_integrate_skipped": primary["integrate_conclusion"] == "skipped",
        "run_50158548544_resilience_succeeded": primary["resilience_conclusion"] == "success",
        "audit_annotation_exit_code_1_present": annotation_exit_1,
        "job_logs_http_403": logs_http == "403",
        "prior_run_50157230929_same_audit_step_failure": same(prior),
        "product_control_50155721607_same_audit_step_failure": same(product),
        "snapshot_has_no_audit_ref": h1["origin_audit_ref_local"] is None
            and h1["remote_audit_ref_present"] is False,
        "lab_evaluation_unmoved": h1["origin_lab_evaluation_ref"] == PREDECESSOR_HEAD,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "evidence_manifest_captured_at": manifest.get("captured_at_utc"),
        "evidence_file_pins": pin_checks,
        "primary_run": primary, "prior_run": prior, "product_control_run": product,
        "audit_annotations_messages": ann_messages,
        "job_logs_http_status": logs_http,
        "job_logs_retrievable_unauthenticated": logs_http == "200",
        "statement": (
            "The 50158548544 TEAM job succeeded and persisted its snapshot. Its AUDIT job "
            "failed inside the 'Independent audit' agent step (exit 1; check-run annotation "
            "'Process completed with exit code 1.') before the gate reader, so no gate file "
            "and no audit branch exist and integrate never ran; the resilience job then "
            "dispatched this resume run. The identical audit-step failure appears on "
            "50157230929 and on product control 50155721607, so this is an audit-leg failure "
            "loop shared across lanes, NOT an evaluation-lane defect and NOT a verdict on the "
            "resumed snapshot. Exact cause is not established: job logs return HTTP 403 "
            "unauthenticated."),
    }


def o6_redispatch_loop() -> dict:
    runs = []
    for name in ("core_runs_page1.json", "core_runs_page2.json"):
        runs += (_api(name) or {}).get("workflow_runs") or []
    concluded = [r for r in runs if r.get("status") == "completed"]
    lane = lambda r: (re.match(r"Core (\S+) dirV", r.get("display_title") or "") or [None, "?"])[1]
    evals = [r for r in runs if lane(r) == "evaluation"]
    evals_concluded = [r for r in evals if r.get("status") == "completed"]
    accepted_state = {}
    cp = REPO / API_DIR_REL / "contents_state_evaluation_lab_evaluation.json"
    if cp.is_file():
        try:
            accepted_state = json.loads(base64.b64decode(load_json(cp)["content"]).decode())
        except Exception:
            accepted_state = {}
    chain = 0
    for r in evals:  # API order is newest first; skip the in-progress current run
        if r.get("status") != "completed":
            continue
        if r.get("conclusion") == "failure":
            chain += 1
        else:
            break
    checks = {
        "no_core_lane_success_in_captured_window":
            sum(1 for r in concluded if r.get("conclusion") == "success") == 0,
        "at_least_three_evaluation_runs_captured": len(evals) >= 3,
        "zero_evaluation_successes":
            sum(1 for r in evals_concluded if r.get("conclusion") == "success") == 0,
        "evaluation_failure_chain_newest_first_ge_3": chain >= 3,
        "current_run_present_in_progress": any(
            r.get("id") == int(RUN_ID) and r.get("status") == "in_progress" for r in runs),
        "accepted_state_continue_recommended_false":
            accepted_state.get("continue_recommended") is False,
        "blocker_file_absent_on_main": _http("contents_blockers_evaluation_main.http") == "404",
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "captured_window": {
            "n_runs": len(runs), "n_concluded": len(concluded),
            "n_success": sum(1 for r in concluded if r.get("conclusion") == "success"),
            "n_failure": sum(1 for r in concluded if r.get("conclusion") == "failure"),
            "n_evaluation_runs": len(evals),
            "evaluation_failure_chain_newest_first": chain},
        "accepted_state_on_lab_evaluation": {
            k: accepted_state.get(k) for k in
            ("continue_recommended", "cycle_status", "proposed_run_id", "accepted_run_id")},
        "blocker_file_http_status": _http("contents_blockers_evaluation_main.http"),
        "statement": (
            "Re-dispatch loop, recorded as a control-plane condition (never edited here): "
            "every completed core-lane run in the captured window concluded failure or "
            "cancellation (zero successes), including a long chain of evaluation resumes; "
            "the accepted state on lab/evaluation says continue_recommended=false and no "
            "blocker file exists on main; the resilience job re-dispatches a resume run "
            "whenever the audit job fails. Each resume manufactures another snapshot instead "
            "of breaking the loop."),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(h1: dict, h2: dict, h3: dict, h4: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    prior_pins = freeze.get("prior_pack_pins_FROZEN") or {}
    prior_pin_checks = {name: sha(REPO / rel) == expected
                        for name, (expected, rel) in {
                            "verification": (prior_pins.get("verification_sha256"), P_VERIF_REL),
                            "replication": (prior_pins.get("replication_sha256"), P_REPL_REL),
                            "hypothesis": (prior_pins.get("hypothesis_sha256"), P_HYP_REL),
                            "freeze": (prior_pins.get("freeze_sha256"), P_FREEZE_REL),
                            "instrument": (prior_pins.get("instrument_sha256"), P_INSTRUMENT_REL),
                            "test": (prior_pins.get("test_sha256"), P_TEST_REL),
                            "runner": (prior_pins.get("runner_sha256"), P_RUNNER_REL),
                        }.items()}
    mount_present = MOUNT.is_dir()
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1} and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token", f"TOKEN_ABSENT_{RUN_ID}") == [],
            "detail": "absent token -> []"},
        "C3_rules_and_accepted_instrument_sha": {
            "holds": (G.sha256_file(REPO / G.RULES_REL) == G.RULES_SHA
                      and G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL) == G.ACCEPTED_INSTRUMENT_SHA),
            "detail": {"rules": G.sha256_file(REPO / G.RULES_REL),
                       "instrument": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)}},
        "C4_frozen_family_member_pins_on_mount": {
            "holds": (h4.get("frozen_family_member_pins_all_match_on_mount")
                      if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": ("all 15 frozen family members re-hash on the current mount"
                       if mount_present else "mount absent (audit job) - NOT a pass")},
        "C5_prior_pack_controls_recorded_true": {
            "holds": h2["checks"]["controls_all_true"]
            and h2["checks"]["replication_identical_excl_ts_elapsed"],
            "detail": "50158548544 recorded controls + replication identity, recomputed in H2"},
        "C6_hypothesis_freeze_instrument_test_pins": {
            "holds": (sha(REPO / HYP_REL) == (freeze.get("hypothesis") or {}).get("sha256")
                      and sha(Path(__file__)) == (freeze.get("instrument") or {}).get("sha256")
                      and sha(REPO / TEST_REL) == (freeze.get("test") or {}).get("sha256")
                      and sha(REPO / RUNNER_REL) == (freeze.get("runner") or {}).get("sha256")
                      and sha(REPO / API_DIR_REL / "MANIFEST.json")
                      == freeze.get("orchestration_evidence_manifest_sha256")),
            "detail": {"hypothesis_sha256": sha(REPO / HYP_REL),
                       "frozen_hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
                       "instrument_sha256_actual": sha(Path(__file__)),
                       "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
                       "test_sha256_actual": sha(REPO / TEST_REL),
                       "frozen_test_sha256": (freeze.get("test") or {}).get("sha256"),
                       "runner_sha256_actual": sha(REPO / RUNNER_REL),
                       "frozen_runner_sha256": (freeze.get("runner") or {}).get("sha256"),
                       "manifest_sha256_actual": sha(REPO / API_DIR_REL / "MANIFEST.json"),
                       "frozen_manifest_sha256": freeze.get("orchestration_evidence_manifest_sha256")}},
        "C7_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)", src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe in this instrument"},
        "C8_mount_head_git_resolved": {
            "holds": (h4.get("mount_head") is not None if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": h4.get("mount_head")},
        "C9_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == 1418670e, lab unmoved at 84ad0cee, no audit ref, snapshot state stamps 50158548544"},
        "C10_prior_50158548544_pack_unmodified": {
            "holds": all(prior_pin_checks.values()),
            "detail": prior_pin_checks},
    }


def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_pack_integrity()
    h3 = h3_state_integrity()
    h4 = h4_precondition_now(hyp488, h2)
    o5 = o5_orchestration_evidence(h1)
    o6 = o6_redispatch_loop()
    ctrl = controls(h1, h2, h3, h4)
    failed = [k for k, v in ctrl.items() if v.get("holds") is False]
    not_applicable = [k for k, v in ctrl.items() if v.get("holds") is None]
    integrity_ok = (not failed and h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    if not integrity_ok:
        verdict = "INTEGRITY_FAILURE"
    elif h4.get("item2_disposition") == "EXECUTE_ITEM2":
        verdict = f"SNAPSHOT_{RESUMED}_VERIFIED__ITEM2_NOW_EXECUTABLE"
    else:
        verdict = f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha(REPO / FREEZE_REL)},
        "instrument": {"path": "evaluation/operational_resume_50162312530.py",
                       "sha256": sha(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "H2_pack_integrity": h2,
        "H3_state_integrity": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "O6_redispatch_loop_reported_only": o6,
        "controls": ctrl, "failed_controls": failed,
        "not_applicable_controls": not_applicable,
        "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls_by_instrument": 0,
        "ls_remote_calls_diagnostic": 1 if h1["ref_sources"]["lab_evaluation"] == "ls-remote" else 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            "Snapshot 50158548544 verified audit-ready (or integrity failure recorded), "
            "the current v68 item-(2) precondition disposition under frozen definitions, and "
            "the public-API orchestration diagnosis. No product-quality, serve, label-soundness "
            "or human-gate claim."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict, "H1_all_pass": h1["all_pass"],
        "H1_durable_delta_persisted": h1["durable_delta_persisted"],
        "H1_promotion_landed": h1["promotion_landed"],
        "H2_all_pass": h2["all_pass"], "H3_all_pass": h3["all_pass"],
        "H4_preconditions": h4.get("preconditions"),
        "H4_item2_disposition": h4.get("item2_disposition"),
        "H4_agrees_with_prior": h4.get("agrees_with_50158548544_H4"),
        "O5_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "O6_checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
        "failed_controls": failed, "not_applicable_controls": not_applicable,
        "out": str(out_path),
    }, indent=1))
    return record["exit_code"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    return run(Path(ap.parse_args(argv).out))


if __name__ == "__main__":
    raise SystemExit(main())
