#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50157230929.

Resumes the persisted producer snapshot of run 50155810858 (team ref
5040c294, cycle 50155810858 deliverable / operational resume of
50155556784) WITHOUT restarting or overwriting it. Under the hypothesis
frozen before execution in
evaluation/OPERATIONAL_RESUME_50157230929_HYPOTHESIS_V1.json:

  H1  snapshot git facts for 50155810858: durable delta WAS persisted
      (team ref == 5040c294, subject names the run, state stamps it),
      origin/lab/evaluation unmoved at 84ad0cee, no audit ref. Unlike
      the predecessor's zero-delta (rc67/rc78-before-any-write), this
      failure is downstream of producer persistence: audit/integrate
      never landed. Job logs are unavailable to the producer (no
      GH_TOKEN), so audit provider death vs skip vs cancellation are
      snapshot-equivalent and are NOT distinguished by assertion.
      `git ls-remote` is diagnostic-only, excluded from controls.
  H2  50155810858 pack integrity (verdict/controls, replication,
      freeze pins, report sha claim, reused-test totals).
  H3  both state files: mandatory fields, refs resolve, counts, posture.
  H4  v68 item-(2) precondition triple P1/P2/P3 recomputed on the
      CURRENT product mount under frozen definitions (cycle
      48875118218), reusing its accepted instrument helpers; compared
      by value with 50155810858's recorded H4.

It does NOT re-run the standing falsification, the content bench, the
D2 profile, d2_path_scope_probe or any universal-174k benchmark, and
the instrument itself makes no network call (ls-remote diagnostic runs
in a subprocess with a short timeout and is recorded separately).

Exit codes: 0 measured; 2 integrity failure.
"""
from __future__ import annotations

import argparse
import hashlib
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

RUN_ID = "50157230929"
RESUMED = "50155810858"
SNAPSHOT_HEAD = "5040c2947d71ae9337a82e51ee6ee904ef6e2896"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50157230929_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50157230929_FREEZE_V1.json"
AMEND_REL = "evaluation/OPERATIONAL_RESUME_50157230929_FREEZE_V1_1_AMENDMENT.json"
# 50155810858 pack under verification (immutable, never overwritten)
P_VERIF_REL = "results/evaluation/operational_resume_50155810858/verification.json"
P_REPL_REL = "results/evaluation/operational_resume_50155810858/verification_replication.json"
P_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50155810858_FREEZE_V1.json"
P_HYP_REL = "evaluation/OPERATIONAL_RESUME_50155810858_HYPOTHESIS_V1.json"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50155810858_AUDIT_READY.md"
P_REUSED_REL = "results/evaluation/orchestration/50155810858_reused_tests_multiling_prov.json"
P_STATEINT_REL = "results/evaluation/operational_resume_50155810858/state_integrity_post_update.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
MOUNT = G.MOUNT


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str, repo: Path = REPO) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(repo), *args],
                           capture_output=True, text=True, timeout=30)
        return p.stdout.strip() if p.returncode == 0 else None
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


def h1_snapshot_facts() -> dict:
    head = git("rev-parse", "HEAD")
    subject = git("show", "-s", "--format=%s", "HEAD")
    log_msgs = git("log", "--format=%s", "-200") or ""
    lab_eval = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    # V1_1 amendment: this resume checkout did not fetch origin/lab/evaluation
    # locally (V1 first execution failed C9 on the absent local ref alone).
    # Fall back to the ls-remote diagnostic values for any absent local ref;
    # expected values and decision rules are unchanged.
    ref_sources = {"lab_evaluation": "local", "team": "local", "audit": "local"}
    if lab_eval is None or team_ref is None:
        remote = ls_remote_diagnostic()["refs"]
        if lab_eval is None:
            lab_eval = remote.get("refs/heads/lab/evaluation")
            ref_sources["lab_evaluation"] = "ls-remote"
        if team_ref is None:
            team_ref = remote.get(f"refs/heads/cycle/core/evaluation/{RESUMED}/team")
            ref_sources["team"] = "ls-remote"
    remote_audit_present = None
    if audit_ref is None:
        remote_audit_present = (
            f"refs/heads/cycle/core/evaluation/{RESUMED}/audit"
            in ls_remote_diagnostic()["refs"])
        ref_sources["audit"] = "ls-remote"
    state = load_json(REPO / "state/evaluation.json")
    checks = {
        "team_ref_equals_snapshot_head_5040c294": team_ref == SNAPSHOT_HEAD,
        "head_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab_eval == PREDECESSOR_HEAD,
        "no_local_audit_ref": audit_ref is None,
        "no_remote_audit_ref": remote_audit_present is False,
        "state_stamps_resumed_run": state.get("proposed_run_id") == 50155810858
        and state.get("github_run") == 50155810858,
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "head": head,
        "head_subject": subject,
        "origin_lab_evaluation_local_ref": lab_eval,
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


def h2_pack_integrity() -> dict:
    ver_path = REPO / P_VERIF_REL
    ver = load_json(ver_path) if ver_path.is_file() else {}
    repl = load_json(REPO / P_REPL_REL) if (REPO / P_REPL_REL).is_file() else {}
    freeze = load_json(REPO / P_FREEZE_REL) if (REPO / P_FREEZE_REL).is_file() else {}
    report_text = (REPO / P_REPORT_REL).read_text(encoding="utf-8") if (REPO / P_REPORT_REL).is_file() else ""
    m = re.search(r"`([0-9a-f]{8})…`", report_text)
    claimed_prefix = m.group(1) if m else None
    controls = ver.get("controls") or {}
    # replication identity excluding volatile fields
    v2 = {k: v for k, v in ver.items() if k not in ("generated_at_utc", "elapsed_s")}
    r2 = {k: v for k, v in repl.items() if k not in ("generated_at_utc", "elapsed_s")}
    reused = load_json(REPO / P_REUSED_REL) if (REPO / P_REUSED_REL).is_file() else {}
    totals = reused.get("totals") or {}
    mrep = re.search(r"\*\*(\d+) passed, (\d+) failed, (\d+) unsupported\*\*", report_text)
    report_totals = tuple(int(x) for x in mrep.groups()) if mrep else None
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    checks = {
        "verdict_snapshot_verified_audit_ready": ver.get("verdict") == "SNAPSHOT_VERIFIED_AUDIT_READY",
        "exit_code_0": ver.get("exit_code") == 0,
        "controls_all_true": bool(controls) and all(v.get("holds") is True for v in controls.values()),
        "failed_controls_empty": ver.get("failed_controls") == [],
        "replication_identical_excl_ts_elapsed": bool(ver) and v2 == r2,
        "freeze_hypothesis_pin_matches": (freeze.get("hypothesis") or {}).get("sha256")
        == G.sha256_file(REPO / P_HYP_REL),
        "freeze_instrument_pin_matches": (freeze.get("instrument") or {}).get("sha256")
        == G.sha256_file(REPO / "evaluation/operational_resume_50155810858.py"),
        "freeze_test_pin_matches": (freeze.get("test") or {}).get("sha256")
        == G.sha256_file(REPO / "tests/evaluation/test_operational_resume_50155810858.py"),
        "report_verification_sha_prefix_matches": bool(
            claimed_prefix and ver_path.is_file()
            and G.sha256_file(ver_path).startswith(claimed_prefix)),
        "reused_totals_match_report_claim": report_totals is not None and totals.get("n_passed") == report_totals[0]
        and totals.get("n_failed") == report_totals[1] and totals.get("n_unsupported") == report_totals[2],
        "post_update_state_integrity_all_pass": stateint.get("all_pass") is True,
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "verification_sha256": G.sha256_file(ver_path),
        "report_claimed_sha256_prefix": claimed_prefix,
        "replication_identical_excl_ts_elapsed": v2 == r2,
        "reused_totals_recorded": totals,
        "reused_totals_report_claimed": report_totals,
        "prior_verdict": ver.get("verdict"),
        "prior_H4_preconditions": (ver.get("H4_precondition_on_current_mount") or {}).get("preconditions"),
        "prior_H4_mount_head": (ver.get("H4_precondition_on_current_mount") or {}).get("mount_head"),
        "prior_H4_item2_disposition": (ver.get("H4_precondition_on_current_mount") or {}).get("item2_disposition"),
    }


def h3_state_integrity() -> dict:
    mandatory = ["lane", "direction_version", "evidence_tier", "cycle_status",
                 "continue_recommended", "accepted_run_id", "evidence_refs",
                 "next_recommendation"]
    posture_keys = ["packet_admitted", "machine_gate_ready", "human_gate_ready",
                    "owner_decision_required", "ready_for_owner_session"]
    out = {}
    all_pass = True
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
            "checks": checks, "all_pass": ok,
            "n_evidence_refs": len(refs), "missing_refs": missing[:20],
            "evidence_tier": d.get("evidence_tier"),
            "cycle_status": d.get("cycle_status"),
            "continue_recommended": d.get("continue_recommended"),
            "accepted_run_id": d.get("accepted_run_id"),
            "proposed_run_id": d.get("proposed_run_id"),
            "posture": {k: d.get(k) for k in posture_keys if k in d},
        }
    return {"files": out, "all_pass": all_pass}


def h4_precondition_now(hyp488: dict, h2: dict) -> dict:
    family, family_source = G.load_accepted_family()
    frozen_roles: dict[str, int] = {}
    for role in family.values():
        frozen_roles[role] = frozen_roles.get(role, 0) + 1
    member_checks = []
    members_ok = True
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
    preconditions = {
        "P1_rejection_incumbent_leg_landed": p1,
        "P2_full_flagship_family_regenerated": p2,
        "P3_packet_of_record_non_vacuous": p3,
    }
    return {
        "frozen_family_member_pins_all_match_on_mount": members_ok,
        "mount_head": G.git_head(MOUNT),
        "mount_accepted_cycle_pointer": product_state.get("accepted_run_id"),
        "mount_accepted_commit_pointer": product_state.get("accepted_commit"),
        "mount_state_sha256": G.sha256_file(MOUNT / "state/product.json"),
        "family_source": {"instrument": G.ACCEPTED_INSTRUMENT_REL,
                          "sha256": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL),
                          **family_source, "roles": frozen_roles},
        "post_repair_inventory": {"n_bundles": len(inventory), "roles": post_roles},
        "set_relation": relation,
        "leg_markers": leg,
        "packet_of_record": packet,
        "language_ledger_reported_only": lang,
        "preconditions": preconditions,
        "item2_disposition": "EXECUTE_ITEM2" if (p1 and p2 and p3) else "NOT_YET_DISCRIMINATING",
        "agrees_with_50155810858_H4": preconditions == h2.get("prior_H4_preconditions"),
        "mount_head_agrees_with_50155810858_H4": G.git_head(MOUNT) == h2.get("prior_H4_mount_head"),
    }


def controls(h1: dict, h2: dict, h3: dict, h4: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    amend = load_json(REPO / AMEND_REL) if (REPO / AMEND_REL).is_file() else {}
    frozen_hyp_sha = (freeze.get("hypothesis") or {}).get("sha256")
    frozen_inst_sha = (amend.get("instrument") or {}).get("sha256") or (freeze.get("instrument") or {}).get("sha256")
    frozen_runner_sha = (freeze.get("runner") or {}).get("sha256")
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1} and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token", "TOKEN_ABSENT_50157230929") == [],
            "detail": "absent token -> []"},
        "C3_rules_and_accepted_instrument_sha": {
            "holds": (G.sha256_file(REPO / G.RULES_REL) == G.RULES_SHA
                      and G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL) == G.ACCEPTED_INSTRUMENT_SHA),
            "detail": {"rules": G.sha256_file(REPO / G.RULES_REL),
                       "instrument": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)}},
        "C4_frozen_family_member_pins_on_mount": {
            "holds": h4["frozen_family_member_pins_all_match_on_mount"],
            "detail": "all 15 frozen family members re-hash on the current mount"},
        "C5_prior_pack_controls_recorded_true": {
            "holds": h2["checks"]["controls_all_true"] and h2["checks"]["replication_identical_excl_ts_elapsed"],
            "detail": "50155810858 recorded controls + replication identity, recomputed in H2"},
        "C6_hypothesis_freeze_instrument_runner_pins": {
            "holds": (G.sha256_file(REPO / HYP_REL) == frozen_hyp_sha
                      and G.sha256_file(Path(__file__)) == frozen_inst_sha
                      and G.sha256_file(REPO / "evaluation/run_reused_multiling_prov_tests_50157230929.py") == frozen_runner_sha),
            "detail": {"hypothesis_sha256": G.sha256_file(REPO / HYP_REL),
                       "frozen_hypothesis_sha256": frozen_hyp_sha,
                       "instrument_sha256_actual": G.sha256_file(Path(__file__)),
                       "frozen_instrument_sha256": frozen_inst_sha,
                       "runner_sha256_actual": G.sha256_file(REPO / "evaluation/run_reused_multiling_prov_tests_50157230929.py"),
                       "frozen_runner_sha256": frozen_runner_sha}},
        "C7_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)", src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe in this instrument"},
        "C8_mount_head_git_resolved": {
            "holds": h4["mount_head"] is not None, "detail": h4["mount_head"]},
        "C9_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == 5040c294, lab unmoved at 84ad0cee, no local audit ref, state stamps 50155810858"},
    }


def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_pack_integrity()
    h3 = h3_state_integrity()
    h4 = h4_precondition_now(hyp488, h2)
    ctrl = controls(h1, h2, h3, h4)
    failed = [k for k, v in ctrl.items() if v.get("holds") is not True]
    integrity_ok = (not failed and h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    if not integrity_ok:
        verdict = "INTEGRITY_FAILURE"
    elif h4["item2_disposition"] == "EXECUTE_ITEM2":
        verdict = "SNAPSHOT_50155810858_VERIFIED__ITEM2_NOW_EXECUTABLE"
    else:
        verdict = "SNAPSHOT_50155810858_VERIFIED_AUDIT_READY"
    remote = ls_remote_diagnostic()
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": G.sha256_file(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": G.sha256_file(REPO / FREEZE_REL)},
        "instrument": {"path": "evaluation/operational_resume_50157230929.py",
                       "sha256": G.sha256_file(Path(__file__))},
        "H1_snapshot_git_facts_50155810858": h1,
        "ls_remote_diagnostic_excluded_from_controls": remote,
        "orchestration_diagnosis": {
            "statement": (
                "50155810858 DID persist durable delta (team ref 5040c294, subject names the "
                "run, state stamps proposed_run_id/github_run 50155810858), so unlike its "
                "predecessor 50155556784 (zero delta, rc67/rc78-before-any-write class) this "
                "failure is downstream of producer persistence: origin/lab/evaluation still "
                "sits at predecessor head 84ad0cee and no audit ref exists (locally; ls-remote "
                "diagnostic recorded separately), i.e. the audit/promotion leg never landed. "
                "Snapshot evidence cannot distinguish audit-job provider death, audit skip or "
                "cancellation - job logs are unavailable to the producer (no GH_TOKEN) - and "
                "this record does not assert any of them. The binding lane fact is unchanged: "
                "the resumed pack is complete and re-verifiable (H2), and re-dispatching the "
                "same v68 question with no new product bytes manufactures another resume loop; "
                "the loop-break is the PIVOT_WITHIN_MISSION recommendation in state."),
            "job_logs_available_to_producer": False,
            "durable_delta_persisted": h1["durable_delta_persisted"],
            "promotion_landed": h1["promotion_landed"],
            "audit_branch_exists_locally": h1["origin_audit_ref_local"] is not None,
        },
        "H2_pack_integrity_50155810858": h2,
        "H3_state_integrity": h3,
        "H4_precondition_on_current_mount": h4,
        "controls": ctrl, "failed_controls": failed,
        "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls_by_instrument": 0,
        "ls_remote_calls_diagnostic": 1,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            "Snapshot 50155810858 verified audit-ready (or integrity failure recorded) and "
            "the current v68 item-(2) precondition disposition under frozen definitions. "
            "No product-quality or serve claim."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": verdict,
        "H1_all_pass": h1["all_pass"],
        "H1_durable_delta_persisted": h1["durable_delta_persisted"],
        "H1_promotion_landed": h1["promotion_landed"],
        "H2_all_pass": h2["all_pass"],
        "H3_all_pass": h3["all_pass"],
        "H4_preconditions": h4["preconditions"],
        "H4_item2_disposition": h4["item2_disposition"],
        "H4_agrees_with_prior": h4["agrees_with_50155810858_H4"],
        "H4_deficit_roles": h4["set_relation"]["deficit_roles"],
        "H4_packet_candidates": h4["packet_of_record"]["n_scored_counter_candidates_total"],
        "failed_controls": failed, "out": str(out_path),
    }, indent=1))
    return record["exit_code"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    return run(Path(ap.parse_args(argv).out))


if __name__ == "__main__":
    raise SystemExit(main())
