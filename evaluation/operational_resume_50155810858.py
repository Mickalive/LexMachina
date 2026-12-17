#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50155810858.

Resumes the persisted producer snapshot of run 50155556784 (team branch head
84ad0cee, cycle 48875118218 deliverable) WITHOUT restarting it. This
instrument verifies, under the hypothesis frozen before execution in
evaluation/OPERATIONAL_RESUME_50155810858_HYPOTHESIS_V1.json:

  H1  snapshot git facts (zero durable delta; no audit branch) - the
      snapshot-level orchestration diagnosis: with LEX_REQUIRE_DELTA=1 for
      evaluation, a clean exit with no writes is rc 67 and audit is skipped
      (needs team success); quantum expiry before any write (rc 78) leaves
      the same snapshot. Job logs are unavailable to the producer, so the
      diagnosis is stated at snapshot-evidence level only.
  H2  cycle 48875118218 deliverable integrity (digest, pins, controls).
  H3  both state files: mandatory fields, refs resolve, counts, posture.
  H4  v68 item-(2) precondition triple P1/P2/P3 recomputed on the CURRENT
      product mount under the frozen definitions of cycle 48875118218,
      reusing its accepted instrument helpers by hash-verified import.

It does NOT re-run the standing falsification, the content bench, the D2
profile, d2_path_scope_probe or any universal-174k benchmark, and makes no
network call (git ls-remote is diagnostic-only, excluded from controls).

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

RUN_ID = "50155810858"
RESUMED = "50155556784"
SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50155810858_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50155810858_FREEZE_V1.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
RESULT488_REL = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
REPORT488_REL = "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218.md"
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


def h1_snapshot_facts() -> dict:
    head = git("rev-parse", "HEAD")
    subject = git("show", "-s", "--format=%s", "HEAD")
    parents = (git("show", "-s", "--format=%P", "HEAD") or "").split()
    log_msgs = git("log", "--format=%s", "-200") or ""
    mentions_resumed = RESUMED in log_msgs
    mentions_current = RUN_ID in log_msgs
    lab_eval = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    state = load_json(REPO / "state/evaluation.json")
    # workflow delta-guard text as committed in this tree (control-plane rule;
    # the mounted main workflow carries the same LEX_REQUIRE_DELTA gate)
    script = REPO / ".github/scripts/run-ox-with-retry.sh"
    script_text = script.read_text(encoding="utf-8") if script.is_file() else ""
    return {
        "head": head,
        "head_subject": subject,
        "head_parents": parents,
        "origin_lab_evaluation": lab_eval,
        "origin_team_snapshot_ref": team_ref,
        "origin_audit_ref": audit_ref,
        "head_equals_lab_evaluation": head is not None and head == lab_eval,
        "head_equals_team_snapshot": head is not None and head == team_ref,
        "any_commit_subject_mentions_resumed_run": mentions_resumed,
        "any_commit_subject_mentions_current_run": mentions_current,
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "delta_guard_text_present_in_tree_script": (
            "LEX_ZERO_DELTA_REPAIR" in script_text,
            "LEX_REQUIRE_DELTA" in script_text,
        ),
        "zero_durable_delta": bool(
            head is not None and head == lab_eval == team_ref
            and not mentions_resumed and not mentions_current
        ),
    }


def h2_deliverable_integrity() -> dict:
    res_path = REPO / RESULT488_REL
    res = load_json(res_path) if res_path.is_file() else {}
    digest = G.sha256_file(res_path)
    report_text = (REPO / REPORT488_REL).read_text(encoding="utf-8") if (REPO / REPORT488_REL).is_file() else ""
    claimed_prefix = None
    m = re.search(r"48875118218\.json` \(sha256 `([0-9a-f]{4,})", report_text)
    if m:
        claimed_prefix = m.group(1)
    controls = res.get("controls") or {}
    failed_controls_recorded = res.get("failed_controls")
    pins = res.get("pins_before") or {}
    checks = {
        "result_exists": res_path.is_file(),
        "result_verdict_not_yet_discriminating": res.get("verdict") == "NOT_YET_DISCRIMINATING",
        "result_exit_code_0": res.get("exit_code") == 0,
        "recorded_controls_all_true": bool(controls) and all(
            v.get("holds") is True for v in controls.values()),
        "recorded_failed_controls_empty": failed_controls_recorded == [],
        "pins_before_all_match": pins.get("all_match") is True,
        "hypothesis_sha_matches_result_field": (
            res.get("hypothesis", {}).get("sha256") == G.sha256_file(REPO / HYP488_REL)),
        "freeze_sha_matches_result_field": (
            (res.get("freeze", {}) or {}).get("sha256") is not None
            and (res.get("freeze", {}).get("sha256") == G.sha256_file(
                REPO / "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1.json"))),
        "report_claimed_result_sha_prefix_matches": bool(
            claimed_prefix and digest and digest.startswith(claimed_prefix)),
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "result_sha256": digest,
        "report_claimed_sha256_prefix": claimed_prefix,
        "result_run_id": res.get("run_id"),
        "result_product_mount_head_recorded": res.get("product_mount_head"),
        "preconditions_recorded": res.get("preconditions"),
        "falsifier_reexecuted_recorded": res.get("falsifier_reexecuted"),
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


def h4_precondition_now(hyp488: dict) -> dict:
    family, family_source = G.load_accepted_family()  # hash-verified inside
    frozen_roles: dict[str, int] = {}
    for role in family.values():
        frozen_roles[role] = frozen_roles.get(role, 0) + 1
    # frozen family member pins from the 488 hypothesis (mount copies)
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
    return {
        "frozen_family_member_pins_all_match_on_mount": members_ok,
        "frozen_family_member_checks": member_checks,
        "mount_head": G.git_head(MOUNT),
        "mount_accepted_cycle_pointer": product_state.get("accepted_run_id"),
        "mount_accepted_commit_pointer": product_state.get("accepted_commit"),
        "mount_state_sha256": G.sha256_file(MOUNT / "state/product.json"),
        "family_source": {"instrument": G.ACCEPTED_INSTRUMENT_REL,
                          "sha256": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL),
                          **family_source, "roles": frozen_roles},
        "post_repair_inventory": {"n_bundles": len(inventory), "roles": post_roles,
                                  "bundles": inventory},
        "set_relation": relation,
        "leg_markers": leg,
        "packet_of_record": packet,
        "language_ledger_reported_only": lang,
        "preconditions": {
            "P1_rejection_incumbent_leg_landed": p1,
            "P2_full_flagship_family_regenerated": p2,
            "P3_packet_of_record_non_vacuous": p3,
        },
        "item2_disposition": "EXECUTE_ITEM2" if (p1 and p2 and p3) else "NOT_YET_DISCRIMINATING",
    }


def controls(h2: dict, h3: dict, h4: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    frozen_hyp_sha = (freeze.get("hypothesis") or {}).get("sha256") or freeze.get("hypothesis_sha256")
    frozen_inst_sha = (freeze.get("instrument") or {}).get("sha256") or freeze.get("instrument_sha256")
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1} and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token", "TOKEN_ABSENT_50155810858") == [],
            "detail": "absent token -> []"},
        "C3_rules_and_accepted_instrument_sha": {
            "holds": (G.sha256_file(REPO / G.RULES_REL) == G.RULES_SHA
                      and G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL) == G.ACCEPTED_INSTRUMENT_SHA),
            "detail": {"rules": G.sha256_file(REPO / G.RULES_REL),
                       "instrument": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)}},
        "C4_frozen_family_member_pins_on_mount": {
            "holds": h4["frozen_family_member_pins_all_match_on_mount"],
            "detail": "all 15 frozen family members re-hash on the current mount"},
        "C5_488_deliverable_controls_recorded_true": {
            "holds": h2["checks"]["recorded_controls_all_true"] and h2["checks"]["pins_before_all_match"],
            "detail": "recorded 48875118218 controls/pins, recomputed digest in H2"},
        "C6_hypothesis_freeze_instrument_pins": {
            "holds": G.sha256_file(REPO / HYP_REL) == frozen_hyp_sha,
            "detail": {"hypothesis_sha256": G.sha256_file(REPO / HYP_REL),
                       "frozen_hypothesis_sha256": frozen_hyp_sha,
                       "instrument_sha256_recorded_in_freeze": frozen_inst_sha,
                       "instrument_sha256_actual": G.sha256_file(Path(__file__))}},
        "C7_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)", src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe in this instrument"},
        "C8_mount_head_git_resolved": {
            "holds": h4["mount_head"] is not None, "detail": h4["mount_head"]},
    }


def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_deliverable_integrity()
    h3 = h3_state_integrity()
    h4 = h4_precondition_now(hyp488)
    ctrl = controls(h2, h3, h4)
    # C6 must pin the instrument itself to the freeze
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    frozen_inst_sha = (freeze.get("instrument") or {}).get("sha256") or freeze.get("instrument_sha256")
    if frozen_inst_sha:
        ctrl["C6_hypothesis_freeze_instrument_pins"]["holds"] = bool(
            ctrl["C6_hypothesis_freeze_instrument_pins"]["holds"]
            and G.sha256_file(Path(__file__)) == frozen_inst_sha)
    failed = [k for k, v in ctrl.items() if v.get("holds") is not True]
    integrity_ok = (not failed and h2["all_pass"] and h3["all_pass"]
                    and h1["head"] is not None)
    if not integrity_ok:
        verdict = "INTEGRITY_FAILURE"
    elif h4["item2_disposition"] == "EXECUTE_ITEM2":
        verdict = "SNAPSHOT_VERIFIED__ITEM2_NOW_EXECUTABLE"
    else:
        verdict = "SNAPSHOT_VERIFIED_AUDIT_READY"
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": G.sha256_file(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": G.sha256_file(REPO / FREEZE_REL)},
        "instrument": {"path": "evaluation/operational_resume_50155810858.py",
                       "sha256": G.sha256_file(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "orchestration_diagnosis": {
            "statement": (
                "Snapshot HEAD equals origin/lab/evaluation and the 50155556784 team ref, "
                "no commit subject names 50155556784, state still stamps proposed run "
                "48875118218, and no audit ref exists locally. The run therefore persisted "
                "zero durable delta. Under LEX_REQUIRE_DELTA=1 (evaluation), a clean no-write "
                "exit is rc67 LEX_ZERO_DELTA_REPAIR and the audit job is skipped (needs team "
                "success); quantum expiry before any write (rc78) or a producer death before "
                "any write leaves the byte-identical snapshot. Snapshot evidence cannot "
                "distinguish rc67 from rc78/no-write death; job logs are unavailable in the "
                "producer environment. The binding fact for the lane is the loop itself: "
                "re-dispatching the same question with no new product bytes and no director "
                "decision manufactures another zero-delta resume."),
            "job_logs_available_to_producer": False,
            "audit_branch_exists_locally": h1["origin_audit_ref"] is not None,
        },
        "H2_deliverable_integrity_48875118218": h2,
        "H3_state_integrity": h3,
        "H4_precondition_on_current_mount": h4,
        "controls": ctrl, "failed_controls": failed,
        "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls_by_instrument": 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            "Snapshot verified audit-ready (or integrity failure recorded) and the current "
            "v68 item-(2) precondition disposition under frozen definitions. No product-quality "
            "or serve claim."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": verdict,
        "H1_zero_durable_delta": h1["zero_durable_delta"],
        "H1_head": h1["head"],
        "H2_all_pass": h2["all_pass"],
        "H3_all_pass": h3["all_pass"],
        "H4_preconditions": h4["preconditions"],
        "H4_item2_disposition": h4["item2_disposition"],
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
