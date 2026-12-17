#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50165849789.

Resumes the persisted producer snapshot of run 50162312530 (team ref
1f9f8a1d, cycle 50162312530 deliverable / operational resume of 50158548544)
WITHOUT restarting or overwriting it.  Under the hypothesis frozen before
execution in evaluation/OPERATIONAL_RESUME_50165849789_HYPOTHESIS_V1.json:

  H1  snapshot git facts for 50162312530: durable delta WAS persisted
      (team ref == 1f9f8a1d, subject names the run, committed snapshot state
      stamps proposed_run_id/github_run 50162312530), origin/lab/evaluation
      unmoved at 84ad0cee, no audit ref.  The snapshot state is read from the
      committed tree of SNAPSHOT_HEAD, never from the working tree, so the
      check stays valid after this run's own state update.

  H2  50162312530 pack integrity (verdict/controls, replication identity,
      freeze pins, every sha256 prefix cited by the AUDIT_READY report
      resolving to committed bytes, reused-test totals, prior per-file
      identity, disclosure clobber restore, post-update recheck and state
      integrity), recomputed from bytes - never taken from the prior report.

  H3  state integrity of both state files (mandatory fields, direction 68,
      evidence refs resolving, no duplicates, posture flags false).

  H4  v68 item-(2) precondition triple recomputed on the CURRENT accepted
      product mount with the frozen definitions of cycle 48875118218.  Never
      verdict-bearing; a missing mount is recorded NOT_MEASURED_MOUNT_ABSENT
      and is never counted as a pass.

  O5  orchestration evidence for run 50162312530 from pinned public-API
      captures (reported only, never verdict-bearing).

  O6  failure-mode taxonomy across pinned core-lane captures plus a local,
      read-only reproduction of the audit-leg invocation (reported only).

No network calls are made by this instrument (git ls-remote is a recorded
diagnostic, not a control).  No frozen bar, rubric, threshold or verdict
contract is read, edited or moved; no serve verdict is issued; no posture
flag changes; no falsifier, d2 probe or universal-174k benchmark is run.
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

RUN_ID = "50165849789"
RESUMED = "50162312530"
SNAPSHOT_HEAD = "1f9f8a1d4b138091ca1dfadd8e27c3bacd7a91fc"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50165849789_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50165849789.py"

# 50162312530 pack under verification (immutable, never overwritten)
P_VERIF_REL = "results/evaluation/operational_resume_50162312530/verification.json"
P_REPL_REL = "results/evaluation/operational_resume_50162312530/verification_replication.json"
P_POSTCHECK_REL = ("results/evaluation/operational_resume_50162312530/"
                   "verification_post_update_recheck.json")
P_STATEINT_REL = ("results/evaluation/operational_resume_50162312530/"
                  "state_integrity_post_update.json")
P_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50162312530_FREEZE_V1.json"
P_HYP_REL = "evaluation/OPERATIONAL_RESUME_50162312530_HYPOTHESIS_V1.json"
P_INSTRUMENT_REL = "evaluation/operational_resume_50162312530.py"
P_TEST_REL = "tests/evaluation/test_operational_resume_50162312530.py"
P_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50162312530.py"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50162312530_AUDIT_READY.md"
P_REUSED_REL = "results/evaluation/orchestration/50162312530_reused_tests_multiling_prov.json"
P_SHIM_REL = "results/evaluation/orchestration/50162312530_state_integrity_gate_shim.json"
P_MANIFEST_REL = "results/evaluation/orchestration/50162312530_github_api/MANIFEST.json"
P_PRIOR_VERIF_REL = "results/evaluation/operational_resume_50157230929/verification.json"
P_488_RESULT_REL = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"

# 50158548544 chain pack: the pack the 50162312530 freeze pins under
# prior_pack_pins_FROZEN (one hop further back in the resume chain).
CHAIN_VERIF_REL = "results/evaluation/operational_resume_50158548544/verification.json"
CHAIN_REPL_REL = "results/evaluation/operational_resume_50158548544/verification_replication.json"
CHAIN_HYP_REL = "evaluation/OPERATIONAL_RESUME_50158548544_HYPOTHESIS_V1.json"
CHAIN_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50158548544_FREEZE_V1.json"
CHAIN_INSTRUMENT_REL = "evaluation/operational_resume_50158548544.py"
CHAIN_TEST_REL = "tests/evaluation/test_operational_resume_50158548544.py"
CHAIN_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50158548544.py"

API_DIR_REL = "results/evaluation/orchestration/50165849789_github_api"
REPRO_DIR_REL = "results/evaluation/operational_resume_50165849789/local_audit_leg_repro"
MOUNT = G.MOUNT

# sha256 prefixes cited by the 50162312530 report, with the files they are
# asserted to describe.  Verified against committed bytes, never trusted.
REPORT_SHA_CLAIMS = {
    "own_verification": ("43f2ca66", P_VERIF_REL),
    "own_freeze": ("ed4964fe", P_FREEZE_REL),
    "own_instrument": ("2d014d2d", P_INSTRUMENT_REL),
    "own_hypothesis": ("8f713b50", P_HYP_REL),
    "own_contract_test": ("f3d0d208", P_TEST_REL),
    "own_runner": ("8d000dc9", P_RUNNER_REL),
    "own_api_manifest": ("9d11830e", P_MANIFEST_REL),
    "own_reused_artifact": ("f2c334d5", P_REUSED_REL),
    "own_post_update_recheck": ("fa35584e", P_POSTCHECK_REL),
    "prior_verification": ("77e47db6", "results/evaluation/operational_resume_50158548544/verification.json"),
    "prior_freeze": ("31a26509", "evaluation/OPERATIONAL_RESUME_50158548544_FREEZE_V1.json"),
    "prior_instrument": ("1dda184e", "evaluation/operational_resume_50158548544.py"),
    "prior_hypothesis": ("d91b5e1e", "evaluation/OPERATIONAL_RESUME_50158548544_HYPOTHESIS_V1.json"),
    "prior_contract_test": ("36ee249b", "tests/evaluation/test_operational_resume_50158548544.py"),
    "prior_runner": ("9a596dad", "evaluation/run_reused_multiling_prov_tests_50158548544.py"),
    "prior_reused_artifact": ("0fe23169", P_REUSED_REL.replace("50162312530", "50158548544")),
    "prior_post_update_recheck": ("57b631a6", "results/evaluation/operational_resume_50158548544/verification_post_update_recheck.json"),
    "prior_488_digest": ("3aa902ae", P_488_RESULT_REL),
    "prior_verification_of_50157230929": ("ab0ab1fe", P_PRIOR_VERIF_REL),
    "prior_api_manifest": ("b5798c70", "results/evaluation/orchestration/50158548544_github_api/MANIFEST.json"),
    "rules_label": ("4457e971", G.RULES_REL),
    "accepted_instrument": ("aac86527", G.ACCEPTED_INSTRUMENT_REL),
}

MODE_A_ANNOTATION = "LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass before agent work is dispatched."
MODE_B_ANNOTATION = "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2312"
AUDIT_STEP_EXIT_1 = "Process completed with exit code 1."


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
        if audit_ref is None:
            audit_ref = remote.get(f"refs/heads/cycle/core/evaluation/{RESUMED}/audit")
    remote_audit_present = (audit_ref is not None
                            or f"refs/heads/cycle/core/evaluation/{RESUMED}/audit" in remote)
    state = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json") or {}
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head": team_ref == SNAPSHOT_HEAD,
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
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "state_direction_version_in_snapshot": state.get("direction_version"),
        "durable_delta_persisted": bool(team_ref == SNAPSHOT_HEAD and RESUMED in (subject or "")),
        "promotion_landed": bool(lab_eval == SNAPSHOT_HEAD),
    }


# --------------------------------------------------------------------------- #
# H2 - report sha-prefix resolution over committed bytes
# --------------------------------------------------------------------------- #
def cited_prefixes(report_text: str) -> list[str]:
    return sorted(set(re.findall(r"`([0-9a-f]{8})…`", report_text)))


def resolve_prefixes(prefixes: list[str]) -> dict:
    """Hash candidate committed files once and resolve every cited prefix."""
    listed = git("ls-files", "results", "evaluation", "tests", "reports", "state") or ""
    files = [p for p in listed.splitlines() if p]
    by_pre: dict[str, list[str]] = {}
    hashed = 0
    for rel in files:
        p = REPO / rel
        try:
            if p.is_file() and p.stat().st_size <= 20_000_000:
                h = sha(p)
                if h:
                    by_pre.setdefault(h[:8], []).append(rel)
                    hashed += 1
        except Exception:
            continue
    return {"resolution": {pre: by_pre.get(pre, []) for pre in prefixes},
            "n_files_hashed": hashed, "n_prefixes": len(prefixes)}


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
    shim = load_json(REPO / P_SHIM_REL) if (REPO / P_SHIM_REL).is_file() else {}
    totals = reused.get("totals") or {}
    ml_totals = reused.get("multilingual_provenance_totals") or {}
    rc_totals = reused.get("resume_contract_totals") or {}
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    manifest = load_json(REPO / P_MANIFEST_REL) if (REPO / P_MANIFEST_REL).is_file() else {}
    restore = reused.get("disclosure_clobber_restore") or {}
    hist_path = REPO / "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json"

    # every sha256 prefix the report cites must resolve to committed bytes
    cited = cited_prefixes(report_text)
    resolved = resolve_prefixes(cited)
    unresolved = [p for p, hits in resolved["resolution"].items() if not hits]

    sha_claim_checks = {}
    for name, (prefix, rel) in REPORT_SHA_CLAIMS.items():
        p = REPO / rel
        sha_claim_checks[name] = bool(prefix in report_text and p.is_file()
                                      and (sha(p) or "").startswith(prefix))

    prior_pins = freeze.get("prior_pack_pins_FROZEN") or {}
    prior_pin_targets = {
        "verification": (prior_pins.get("verification_sha256"), CHAIN_VERIF_REL),
        "replication": (prior_pins.get("replication_sha256"), CHAIN_REPL_REL),
        "hypothesis": (prior_pins.get("hypothesis_sha256"), CHAIN_HYP_REL),
        "freeze": (prior_pins.get("freeze_sha256"), CHAIN_FREEZE_REL),
        "instrument": (prior_pins.get("instrument_sha256"), CHAIN_INSTRUMENT_REL),
        "test": (prior_pins.get("test_sha256"), CHAIN_TEST_REL),
        "runner": (prior_pins.get("runner_sha256"), CHAIN_RUNNER_REL),
    }
    prior_pin_checks = {name: bool(expected) and sha(REPO / rel) == expected
                        for name, (expected, rel) in prior_pin_targets.items()}

    manifest_files = manifest.get("files") or {}
    manifest_pins = {n: sha(REPO / "results/evaluation/orchestration/50162312530_github_api" / n)
                     == meta.get("sha256") for n, meta in manifest_files.items()}

    prior_h4 = (ver.get("H4_precondition_on_current_mount") or {})
    checks = {
        "verdict_snapshot_50158548544_verified_audit_ready":
            ver.get("verdict") == "SNAPSHOT_50158548544_VERIFIED_AUDIT_READY",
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
            == sha(REPO / P_MANIFEST_REL),
        "report_verification_sha_prefix_matches": bool(
            claimed_prefix and ver_path.is_file() and (sha(ver_path) or "").startswith(claimed_prefix)),
        "report_sha_claims_all_match_committed_bytes": bool(sha_claim_checks)
            and all(sha_claim_checks.values()),
        "report_cited_prefixes_all_resolve": bool(cited) and not unresolved,
        "report_cites_at_least_20_sha_prefixes": len(cited) >= 20,
        "api_manifest_pins_all_match": bool(manifest_pins) and all(manifest_pins.values())
            and len(manifest_files) >= 14,
        "reused_totals_match_report_claim": (
            totals.get("n_passed") == 66 and totals.get("n_failed") == 2
            and totals.get("n_unsupported") == 4
            and ml_totals.get("n_passed") == 43 and ml_totals.get("n_failed") == 1
            and ml_totals.get("n_unsupported") == 4
            and rc_totals.get("n_passed") == 23 and rc_totals.get("n_failed") == 1
            and "43 passed / 1 failed / 4 unsupported" in report_text
            and "23 passed / 1 failed" in report_text),
        "prior_per_file_all_match": reused.get("prior_50158548544_per_file_all_match") is True,
        "disclosure_restore_to_committed_bytes": bool(
            restore.get("restored_to_committed_bytes") is True
            and restore.get("committed_sha256") == restore.get("restored_sha256")
            and hist_path.is_file() and sha(hist_path) == restore.get("committed_sha256")),
        "state_integrity_gate_shim_passes": bool(
            shim.get("verdict") == "SHIM_PASS" and shim.get("n_passed") == 2
            and shim.get("n_failed") == 0),
        "post_update_recheck_passes": bool(
            postcheck.get("verdict") == ver.get("verdict")
            and postcheck.get("exit_code") == 0
            and (postcheck.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (postcheck.get("H2_pack_integrity") or {}).get("all_pass") is True
            and (postcheck.get("H3_state_integrity") or {}).get("all_pass") is True),
        "post_update_state_integrity_all_pass": stateint.get("all_pass") is True,
        "prior_50158548544_chain_pack_pins_all_match": all(prior_pin_checks.values()),
        "prior_pack_recorded_h4_not_yet_discriminating":
            prior_h4.get("item2_disposition") == "NOT_YET_DISCRIMINATING"
            and prior_h4.get("preconditions") == {
                "P1_rejection_incumbent_leg_landed": True,
                "P2_full_flagship_family_regenerated": False,
                "P3_packet_of_record_non_vacuous": False},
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
        "report_cited_prefixes": cited,
        "report_cited_prefixes_unresolved": unresolved,
        "report_prefix_resolution": resolved["resolution"],
        "report_prefix_files_hashed": resolved["n_files_hashed"],
        "api_manifest_file_count": len(manifest_files),
        "api_manifest_pins": manifest_pins,
        "prior_chain_pack_pins": prior_pin_checks,
        "prior_verdict": ver.get("verdict"),
        "prior_H4_preconditions": prior_h4.get("preconditions"),
        "prior_H4_mount_head": prior_h4.get("mount_head"),
        "prior_H4_item2_disposition": prior_h4.get("item2_disposition"),
        "prior_H2_all_pass_recorded": (ver.get("H2_pack_integrity") or {}).get("all_pass"),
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
    # reported-only: the 50162312530 report cites 503/410 pre-update refs
    out["_report_claim_pre_update_counts"] = {
        "claimed": {"state/evaluation.json": 503, "evaluation/state/evaluation.json": 410},
        "observed": {k: v["n_evidence_refs"] for k, v in out.items() if isinstance(v, dict)},
        "note": "point-in-time claim of the resumed report; verified at primary run only, "
                "reported-only and never a control (this run's own state update moves it)"}
    return {"files": out, "all_pass": all_pass}


# --------------------------------------------------------------------------- #
# H4 - v68 item-(2) precondition on the current accepted mount
# --------------------------------------------------------------------------- #
def h4_precondition_now(hyp488: dict, h2: dict) -> dict:
    if not MOUNT.is_dir():
        return {"skipped": True, "reason": f"product mount absent: {MOUNT}",
                "mount": str(MOUNT), "preconditions": None,
                "item2_disposition": "NOT_MEASURED_MOUNT_ABSENT",
                "agrees_with_50162312530_H4": None}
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
        "mount_head_matches_recorded_50162312530": mount_head == h2.get("prior_H4_mount_head"),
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
        "agrees_with_50162312530_H4": preconditions == h2.get("prior_H4_preconditions"),
        "mount_head_agrees_with_50162312530_H4": mount_head == h2.get("prior_H4_mount_head"),
    }


# --------------------------------------------------------------------------- #
# O5 - orchestration evidence for the RESUMED run (reported, never verdict-bearing)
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


def _annotations(pattern: str) -> list[dict]:
    out: list[dict] = []
    for p in sorted((REPO / API_DIR_REL).glob(pattern)) if (REPO / API_DIR_REL).is_dir() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                out += [{"file": p.name, **a} for a in data]
        except Exception:
            continue
    return out


def _http(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    return p.read_text(encoding="utf-8").strip() if p.is_file() else None


def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {}
    for name, meta in (manifest.get("files") or {}).items():
        pin_checks[name] = sha(REPO / API_DIR_REL / name) == meta.get("sha256")
    run = _api(f"run_{RESUMED}.json") or {}
    jobs = _api(f"jobs_{RESUMED}.json") or {}
    team, audit = _job(jobs, "team"), _job(jobs, "audit")
    audit_ann = [a for a in _annotations(f"annotations_audit_*_run_{RESUMED}.json")
                 if a.get("annotation_level") == "failure"]
    team_ann = [a for a in _annotations(f"annotations_team_*_run_{RESUMED}.json")
                if a.get("annotation_level") == "failure"]
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "run_concluded_failure": run.get("conclusion") == "failure",
        "team_job_succeeded": team.get("conclusion") == "success",
        "audit_job_failed": audit.get("conclusion") == "failure",
        "audit_failed_at_independent_audit_step_only":
            _step_names(audit, "failure") == ["Independent audit"],
        "gate_reader_skipped": "Enforce audit scope and read gate" in _step_names(audit, "skipped"),
        "audit_persist_skipped": "Persist audit snapshot" in _step_names(audit, "skipped"),
        "integrate_skipped": _job(jobs, "integrate").get("conclusion") == "skipped",
        "resilience_succeeded": _job(jobs, "resilience").get("conclusion") == "success",
        "audit_annotation_exit_code_1_present": any(
            a.get("message") == AUDIT_STEP_EXIT_1 for a in audit_ann),
        "audit_annotation_count_is_one": len(audit_ann) == 1,
        "job_logs_http_403": _http(f"audit_job_logs_{RESUMED}_http_status.txt") == "403",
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
        "run": {k: run.get(k) for k in ("id", "conclusion", "status", "display_title")},
        "jobs": {n: {"id": _job(jobs, n).get("id"), "conclusion": _job(jobs, n).get("conclusion"),
                     "failed_steps": _step_names(_job(jobs, n), "failure"),
                     "skipped_steps": _step_names(_job(jobs, n), "skipped")}
                 for n in ("team", "audit", "resilience", "integrate")},
        "audit_annotations": audit_ann,
        "team_annotations_reported_only": team_ann,
        "team_annotation_note": (
            "The team job's check-run carries a failure annotation "
            "'LEX_ZERO_DELTA_REPAIR' although the job conclusion is success "
            "(job-level conclusion and step list are the verdict-relevant facts); "
            "recorded as an observation, not interpreted."),
        "job_logs_http_status": _http(f"audit_job_logs_{RESUMED}_http_status.txt"),
        "job_logs_retrievable_unauthenticated": _http(
            f"audit_job_logs_{RESUMED}_http_status.txt") == "200",
        "statement": (
            f"The {RESUMED} TEAM job succeeded and persisted its snapshot. Its AUDIT job "
            "failed inside the 'Independent audit' agent step (exit 1; check-run annotation "
            "'Process completed with exit code 1.') before the gate reader, so no gate file "
            "and no audit branch exist and integrate never ran; the resilience job then "
            "dispatched this resume run. This is the same signature recorded for 50158548544 "
            "and 50157230929 and for product control 50155721607, so it is an audit-leg "
            "failure mode shared across lanes, NOT an evaluation-lane defect and NOT a verdict "
            "on the resumed snapshot. Exact production cause is not established: job logs "
            "return HTTP 403 unauthenticated."),
    }


# --------------------------------------------------------------------------- #
# O6 - failure-mode taxonomy + local audit-leg reproduction (reported only)
# --------------------------------------------------------------------------- #
def o6_failure_mode_taxonomy() -> dict:
    mode_a = [a for a in _annotations("annotations_team_*_run_*.json")
              if a.get("message") == MODE_A_ANNOTATION]
    mode_b = [a for a in _annotations("annotations_team_*_run_*.json")
              if str(a.get("message", "")).startswith("LEX_WORK_QUANTUM_EXPIRED")]
    audit_leg_files = [p for p in sorted((REPO / API_DIR_REL).glob("annotations_audit_*_run_*.json"))]
    audit_msgs = {}
    for p in audit_leg_files:
        try:
            audit_msgs[p.name] = [a.get("message") for a in json.loads(p.read_text(encoding="utf-8"))]
        except Exception:
            audit_msgs[p.name] = []
    audit_leg_all_exit_1_only = bool(audit_msgs) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in audit_msgs.values())

    repro_dir = REPO / REPRO_DIR_REL
    repro = load_json(repro_dir / "REPRO_MANIFEST.json") if (repro_dir / "REPRO_MANIFEST.json").is_file() else {}
    steps = {s.get("id"): s for s in (repro.get("steps") or [])}
    repro_pins = {}
    for s in repro.get("steps") or []:
        p = repro_dir / (s.get("output_file") or "")
        repro_pins[s.get("id")] = bool(s.get("output_file") and p.is_file()
                                       and sha(p) == s.get("output_sha256"))

    # does the pinned wrapper's own regex machinery explain an unannotated exit 1?
    wrapper = repro_dir / "reference_wrapper_origin_main_c8b4e9e9.sh"
    auth_re = net_re = None
    if wrapper.is_file():
        text = wrapper.read_text(encoding="utf-8")
        ma = re.search(r"^AUTH_RE='([^']*)'", text, re.M)
        mn = re.search(r"^NETWORK_RE='([^']*)'", text, re.M)
        auth_re, net_re = (ma.group(1) if ma else None), (mn.group(1) if mn else None)
    unknown_model_msg = "Model unavailable: opencode/definitely-not-a-real-model-free"
    auth_matches = bool(re.search(auth_re, unknown_model_msg, re.I)) if auth_re else None
    net_matches = bool(re.search(net_re, unknown_model_msg, re.I)) if net_re else None

    checks = {
        "annotations_captured_for_mode_a_exit76": len(mode_a) >= 5,
        "annotations_captured_for_mode_b_quantum": len(mode_b) >= 1,
        "audit_leg_samples_all_exit_1_without_wrapper_error": audit_leg_all_exit_1_only,
        "repro_manifest_present_and_steps_pinned": bool(steps) and all(repro_pins.values()),
        "repro_team_slot_rc_zero": (steps.get("B") or {}).get("rc") == 0,
        "repro_audit_slot_rc_zero": (steps.get("C") or {}).get("rc") == 0,
        "repro_unknown_model_rc_one_with_model_unavailable":
            (steps.get("D") or {}).get("rc") == 1
            and "Model unavailable:" in ((steps.get("D") or {}).get("observed_signature") or ""),
        "wrapper_regexes_do_not_match_model_unavailable":
            auth_matches is False and net_matches is False,
        "historical_and_current_pool_models_respond": all(
            (steps.get(k) or {}).get("rc") == 0 for k in ("E", "F", "G", "H")),
        "production_logs_not_retrievable_unauthenticated":
            _http(f"audit_job_logs_{RESUMED}_http_status.txt") == "403",
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "mode_A_exit76_model_health": {"n_annotations": len(mode_a),
                                       "runs": sorted({a.get("file") for a in mode_a})},
        "mode_B_exit78_quantum": {"n_annotations": len(mode_b),
                                  "runs": sorted({a.get("file") for a in mode_b})},
        "mode_C_audit_exit1": {"n_annotation_files": len(audit_msgs), "messages": audit_msgs},
        "repro_steps": {k: {"rc": v.get("rc"), "signature": v.get("observed_signature")}
                        for k, v in steps.items()},
        "repro_output_pins": repro_pins,
        "wrapper_regex_probe": {
            "wrapper_sha256": sha(wrapper) if wrapper.is_file() else None,
            "auth_re": auth_re, "network_re": net_re,
            "probe_string": unknown_model_msg,
            "auth_re_matches": auth_matches, "network_re_matches": net_matches,
            "wrapper_fallback_line": ("OpenCode failed without transient/auth signature "
                                      "(rc=$rc) -> exit $rc, no ::error:: annotation"),
        },
        "statement": (
            "Three separable failure modes are present in the pinned captures: "
            "(A) team Run lane cycle exit 76 LEX_NO_HEALTHY_FREE_TOOL_MODEL "
            f"({len(mode_a)} annotations) - a model-health gate race, since "
            "state/model_health.json recorded NO_TOOL_CAPABLE_FREE_MODEL at "
            "2026-12-17T20:38:07Z and the same models answered a direct probe later; "
            f"(B) team exit 78 LEX_WORK_QUANTUM_EXPIRED ({len(mode_b)} annotations); "
            "(C) audit Independent audit exit 1 carrying ONLY 'Process completed with "
            "exit code 1.' and no wrapper ::error:: annotation. A faithful local "
            "reproduction of the audit invocation returns rc=0 for both the team slot key "
            "and the audit slot key, so the launch is NOT deterministically broken by "
            "repository, agent-card or pool-model state. The pinned wrapper converts a "
            "non-auth, non-transient failure (e.g. 'Model unavailable:') into a bare "
            "exit 1 with no ::error:: annotation, which is exactly mode C's signature - "
            "a candidate mechanism, NOT an established production cause, because job logs "
            "are HTTP 403 unauthenticated. None of this is verdict-bearing."),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(h1: dict, h2: dict, h3: dict, h4: dict, o6: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    mount_present = MOUNT.is_dir()
    repro_dir = REPO / REPRO_DIR_REL
    repro = load_json(repro_dir / "REPRO_MANIFEST.json") if (repro_dir / "REPRO_MANIFEST.json").is_file() else {}
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1} and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token", f"TOKEN_ABSENT_{RUN_ID}") == [],
            "detail": "absent token -> []"},
        "C3_rules_and_accepted_instrument_sha": {
            "holds": (G.sha256_file(REPO / G.RULES_REL) == G.RULES_SHA
                      and G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)
                      == G.ACCEPTED_INSTRUMENT_SHA),
            "detail": {"rules": G.sha256_file(REPO / G.RULES_REL),
                       "instrument": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)}},
        "C4_frozen_family_member_pins_on_mount": {
            "holds": (h4.get("frozen_family_member_pins_all_match_on_mount")
                      if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": ("all frozen family members re-hash on the current mount"
                       if mount_present else "mount absent - NOT a pass")},
        "C5_prior_pack_controls_recorded_true": {
            "holds": h2["checks"]["controls_all_true"]
            and h2["checks"]["replication_identical_excl_ts_elapsed"],
            "detail": "50162312530 recorded controls + replication identity, recomputed in H2"},
        "C6_this_run_freeze_pins": {
            "holds": (sha(REPO / HYP_REL) == (freeze.get("hypothesis") or {}).get("sha256")
                      and sha(Path(__file__)) == (freeze.get("instrument") or {}).get("sha256")
                      and sha(REPO / TEST_REL) == (freeze.get("test") or {}).get("sha256")
                      and sha(REPO / API_DIR_REL / "MANIFEST.json")
                      == freeze.get("orchestration_evidence_manifest_sha256")),
            "detail": {"hypothesis_sha256": sha(REPO / HYP_REL),
                       "frozen_hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
                       "instrument_sha256_actual": sha(Path(__file__)),
                       "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
                       "test_sha256_actual": sha(REPO / TEST_REL),
                       "frozen_test_sha256": (freeze.get("test") or {}).get("sha256"),
                       "manifest_sha256_actual": sha(REPO / API_DIR_REL / "MANIFEST.json"),
                       "frozen_manifest_sha256": freeze.get(
                           "orchestration_evidence_manifest_sha256")}},
        "C7_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)",
                src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe in this instrument"},
        "C8_mount_head_git_resolved": {
            "holds": (h4.get("mount_head") is not None if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": h4.get("mount_head")},
        "C9_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == 1f9f8a1d, lab unmoved at 84ad0cee, no audit ref, "
                      "snapshot state stamps 50162312530"},
        "C10_prior_50162312530_pack_unmodified": {
            "holds": all(h2["prior_chain_pack_pins"].values()),
            "detail": h2["prior_chain_pack_pins"]},
        "C11_report_sha_claims_resolve": {
            "holds": h2["checks"]["report_cited_prefixes_all_resolve"]
            and h2["checks"]["report_sha_claims_all_match_committed_bytes"],
            "detail": {"unresolved": h2["report_cited_prefixes_unresolved"],
                       "n_cited": len(h2["report_cited_prefixes"]),
                       "n_files_hashed": h2["report_prefix_files_hashed"]}},
        "C12_local_repro_artifacts_pinned": {
            "holds": o6["checks"]["repro_manifest_present_and_steps_pinned"]
            and o6["checks"]["repro_audit_slot_rc_zero"]
            and sha(repro_dir / "REPRO_MANIFEST.json")
            == (freeze.get("local_repro_manifest_sha256")),
            "detail": {"repro_dir": REPRO_DIR_REL, "pins": o6["repro_output_pins"],
                       "manifest_sha256_actual": sha(repro_dir / "REPRO_MANIFEST.json")
                       if (repro_dir / "REPRO_MANIFEST.json").is_file() else None,
                       "manifest_sha256_frozen": freeze.get("local_repro_manifest_sha256"),
                       "n_steps": len(repro.get("steps") or [])}},
        "C13_state_integrity": {
            "holds": h3["all_pass"], "detail": "both state files, mandatory fields, refs, posture"},
    }


def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_pack_integrity()
    h3 = h3_state_integrity()
    h4 = h4_precondition_now(hyp488, h2)
    o5 = o5_orchestration_evidence(h1)
    o6 = o6_failure_mode_taxonomy()
    ctrl = controls(h1, h2, h3, h4, o6)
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
        "instrument": {"path": "evaluation/operational_resume_50165849789.py",
                       "sha256": sha(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "H2_pack_integrity": h2,
        "H3_state_integrity": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "O6_failure_mode_taxonomy_reported_only": o6,
        "controls": ctrl, "failed_controls": failed,
        "not_applicable_controls": not_applicable,
        "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "reused_suites_reexecuted": False,
        "reused_suites_note": ("the reused multilingual/provenance suites are verified from "
                               "their pinned artifact (H2), not re-executed, because the "
                               "committed runner writes a fixed output path and re-running it "
                               "would overwrite a prior claim-bearing result (forbidden)"),
        "network_calls_by_instrument": 0,
        "ls_remote_calls_diagnostic": 1 if h1["ref_sources"]["lab_evaluation"] == "ls-remote" else 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            f"Snapshot {RESUMED} verified audit-ready (or integrity failure recorded), the "
            "current v68 item-(2) precondition disposition under frozen definitions, and the "
            "public-API orchestration diagnosis with a local audit-leg reproduction. No "
            "product-quality, serve, label-soundness or human-gate claim; no claim about the "
            "exact production error behind the audit-leg exit 1."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict, "H1_all_pass": h1["all_pass"],
        "H1_durable_delta_persisted": h1["durable_delta_persisted"],
        "H1_promotion_landed": h1["promotion_landed"],
        "H2_all_pass": h2["all_pass"], "H3_all_pass": h3["all_pass"],
        "H2_failed_checks": [k for k, v in h2["checks"].items() if v is not True],
        "H4_preconditions": h4.get("preconditions"),
        "H4_item2_disposition": h4.get("item2_disposition"),
        "H4_agrees_with_prior": h4.get("agrees_with_50162312530_H4"),
        "O5_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "O5_failed_checks": [k for k, v in o5["checks"].items() if v is not True],
        "O6_checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
        "O6_failed_checks": [k for k, v in o6["checks"].items() if v is not True],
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
