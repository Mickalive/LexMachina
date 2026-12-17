#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50181267821.

Resumes the persisted producer snapshot of run 50174415589 (team ref
1bc3682eb42a6d4ccade98577066d53ac0fbe63f) WITHOUT restarting or overwriting it.
Under the hypothesis frozen before this instrument's execution
(evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json):

  H1  snapshot git facts of 50174415589: durable delta persisted (team ref ==
      SNAPSHOT_HEAD, subject names the run), origin/lab/evaluation unmoved at
      84ad0cee, no audit ref, committed snapshot state still stamps prior run
      50165849789 (producer validation gap), and the missing pack files of the
      50174415589 verification are absent.

  H2  prior 50165849789 verification pack integrity, recomputed from committed
      bytes (through the committed, frozen verifier helper of run 50174415589,
      cross-checked against its declared pins and report SHA claims).

  H3  the valid artifacts persisted by run 50174415589: hypothesis, untouched
      verifier instrument, 14/14 wrapper-reachability record, minimal CA
      benchmark wrapper+engine records matching the accepted baseline on every
      measurement-bearing field and frozen pins, and the 12-file API manifest.

  H4  v68 item-(2) precondition triple on the CURRENT accepted product mount
      under the frozen definitions of cycle 48875118218 (never verdict-bearing).

  O5  orchestration evidence for resumed run 50174415589 from pinned public-API
      captures taken by this run (reported only): team success, audit failure
      at 'Independent audit' only with bare exit-1 annotation, gate/persist
      skipped, integrate skipped, resilience success, logs HTTP 403.

  O6  inherited-instrument diagnostic (preserved negative result), historical
      failure-mode re-count and wrapper reachability recorded-only facts.

No network calls are made by this instrument.  It re-runs no benchmark, no
falsifier, no d2 probe, no 174k benchmark; it modifies no prior artifact and no
frozen bar/rubric/threshold/verdict contract.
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
from evaluation import operational_resume_50174415589 as P  # noqa: E402

RUN_ID = "50181267821"
RESUMED = "50174415589"
SNAPSHOT_HEAD = "1bc3682eb42a6d4ccade98577066d53ac0fbe63f"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50174415589_PARTIAL_DELTA_VERIFIED_AUDIT_READY"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50181267821.py"
INSTRUMENT_REL = "evaluation/operational_resume_50181267821.py"

API_DIR_REL = "results/evaluation/orchestration/50181267821_github_api"
PRIOR_API_DIR_REL = "results/evaluation/orchestration/50174415589_github_api"
REACH_REL = "results/evaluation/operational_resume_50174415589/wrapper_reachability/reachability.json"
REACH_INSTRUMENT_REL = "evaluation/wrapper_annotation_reachability_50174415589.py"
DIAG_REL = "results/evaluation/operational_resume_50181267821/diagnostic_inherited_verifier_50174415589.json"
REFS_REL = "results/evaluation/operational_resume_50181267821/remote_refs_diagnostic.txt"
BENCH_REL = "results/evaluation/minimal_ca_falsify_benchmark/50174415589.json"
ENGINE_REL = "results/evaluation/minimal_ca_falsify_benchmark/50174415589_engine_mapping_free_recall_falsifier.json"
BASELINE_REL = "results/evaluation/minimal_ca_falsify_benchmark/40237863325.json"
BENCH_REPORT_REL = "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50174415589.md"
LEDGER_HYP_REL = "evaluation/QUANTUM_DEATH_LEDGER_HYPOTHESIS.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
MOUNT = G.MOUNT

H_501744 = "evaluation/OPERATIONAL_RESUME_50174415589_HYPOTHESIS_V1.json"
I_501744 = "evaluation/operational_resume_50174415589.py"

AUDIT_STEP_EXIT_1 = "Process completed with exit code 1."
MODE_A_ANNOTATION = P.MODE_A_ANNOTATION
MODE_B_ANNOTATION_PREFIX = P.MODE_B_ANNOTATION_PREFIX
ZERO_DELTA_TOKEN = P.ZERO_DELTA_TOKEN
QUANTUM_SECONDS = P.QUANTUM_SECONDS


def sha(p: Path) -> str | None:
    return G.sha256_file(p)


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=60)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def git_show_json(rev: str, rel: str) -> dict | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# H1 - snapshot git facts (resumed run 50174415589)
# --------------------------------------------------------------------------- #
def h1_snapshot_facts() -> dict:
    subject = git("show", "-s", "--format=%s", SNAPSHOT_HEAD)
    lab_eval_local = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref_local = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    remote_refs_text = (REPO / REFS_REL).read_text(encoding="utf-8") if (REPO / REFS_REL).is_file() else ""
    remote_audit_present = f"refs/heads/cycle/core/evaluation/{RESUMED}/audit" in remote_refs_text
    remote_team = None
    remote_lab = None
    for line in remote_refs_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == f"refs/heads/cycle/core/evaluation/{RESUMED}/team":
            remote_team = parts[0]
        if len(parts) == 2 and parts[1] == "refs/heads/lab/evaluation":
            remote_lab = parts[0]
    lab_eval = lab_eval_local or remote_lab
    team_ref = team_ref_local or remote_team
    state = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json") or {}
    state2 = git_show_json(SNAPSHOT_HEAD, "evaluation/state/evaluation.json") or {}
    missing_expected = []
    for rel in (f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
                f"tests/evaluation/test_operational_resume_{RESUMED}.py",
                f"results/evaluation/operational_resume_{RESUMED}/verification.json",
                f"results/evaluation/operational_resume_{RESUMED}/verification_replication.json",
                f"evaluation/state_update_{RESUMED}.py",
                f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"):
        if git("cat-file", "-e", f"{SNAPSHOT_HEAD}:{rel}") is None:
            missing_expected.append(rel)
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head": team_ref == SNAPSHOT_HEAD
            and (remote_team is None or remote_team == SNAPSHOT_HEAD),
        "snapshot_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab_eval == PREDECESSOR_HEAD
            and (remote_lab is None or remote_lab == PREDECESSOR_HEAD),
        "no_local_audit_ref": audit_ref is None,
        "no_remote_audit_ref_in_capture": remote_audit_present is False,
        "snapshot_state_still_stamps_prior_50165849789": (
            state.get("proposed_run_id") == 50165849789
            and state.get("github_run") == 50165849789
            and state2.get("proposed_run_id") == 50165849789
            and state2.get("github_run") == 50165849789),
        "snapshot_state_direction_68": state.get("direction_version") == 68,
        "ref_sources_recorded": bool(remote_refs_text),
        "expected_501744_pack_files_absent_from_snapshot": len(missing_expected) == 6,
        "snapshot_has_partial_resume_work": git(
            "cat-file", "-e", f"{SNAPSHOT_HEAD}:{H_501744}") is not None
            and git("cat-file", "-e", f"{SNAPSHOT_HEAD}:{I_501744}") is not None,
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "snapshot_head": SNAPSHOT_HEAD, "snapshot_subject": subject,
        "origin_lab_evaluation_ref": lab_eval,
        "origin_team_snapshot_ref": team_ref,
        "remote_team_ref_captured": remote_team,
        "remote_lab_evaluation_ref_captured": remote_lab,
        "origin_audit_ref_local": audit_ref,
        "remote_audit_ref_present_in_capture": remote_audit_present,
        "remote_refs_capture_file": REFS_REL,
        "ref_sources": {"lab_evaluation": "local" if lab_eval_local else "captured_remote_refs",
                        "team": "local" if team_ref_local else "captured_remote_refs"},
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "state_direction_version_in_snapshot": state.get("direction_version"),
        "missing_501744_pack_files": missing_expected,
        "durable_partial_delta_persisted": bool(
            team_ref == SNAPSHOT_HEAD and RESUMED in (subject or "")),
        "promotion_landed": bool(lab_eval == SNAPSHOT_HEAD),
    }


# --------------------------------------------------------------------------- #
# H2 - prior 50165849789 pack integrity (reused committed helper, re-derived)
# --------------------------------------------------------------------------- #
def h2_prior_pack_integrity() -> dict:
    prior = P.h2_pack_integrity()
    ver_path = REPO / P.P_VERIF_REL
    ver = load_json(ver_path) if ver_path.is_file() else {}
    freeze_p = load_json(REPO / P.P_FREEZE_REL) if (REPO / P.P_FREEZE_REL).is_file() else {}
    explicit = {
        "prior_verdict_audit_ready":
            ver.get("verdict") == "SNAPSHOT_50162312530_VERIFIED_AUDIT_READY",
        "prior_exit_0": ver.get("exit_code") == 0,
        "prior_failed_controls_empty": ver.get("failed_controls") == [],
        "prior_h1_h2_h3_all_pass_recorded": bool(
            (ver.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (ver.get("H2_pack_integrity") or {}).get("all_pass") is True
            and (ver.get("H3_state_integrity") or {}).get("all_pass") is True),
        "prior_h2_helper_all_pass": prior.get("all_pass") is True,
        "prior_h2_all_checks_true": bool(prior.get("checks"))
            and all(v is True for v in prior["checks"].values()),
        "prior_freeze_hypothesis_pin": (freeze_p.get("hypothesis") or {}).get("sha256")
            == sha(REPO / P.P_HYP_REL),
        "prior_freeze_instrument_pin": (freeze_p.get("instrument") or {}).get("sha256")
            == sha(REPO / P.P_INSTRUMENT_REL),
        "prior_freeze_test_pin": (freeze_p.get("test") or {}).get("sha256")
            == sha(REPO / P.P_TEST_REL),
        "prior_report_cited_prefixes_unresolved_empty":
            prior.get("report_cited_prefixes_unresolved") == [],
        "prior_report_cited_prefixes_at_least_20":
            len(prior.get("report_cited_prefixes") or []) >= 20,
    }
    checks = {**explicit,
              "prior_h2_failed_checks_empty":
                  [k for k, v in (prior.get("checks") or {}).items() if v is not True] == []}
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "prior_h2_checks": prior.get("checks"),
        "prior_h2_all_pass": prior.get("all_pass"),
        "prior_verification_sha256": sha(ver_path),
        "prior_replication_sha256": prior.get("replication_sha256"),
        "prior_post_update_recheck_sha256": prior.get("post_update_recheck_sha256"),
        "prior_report_cited_prefixes_count": len(prior.get("report_cited_prefixes") or []),
        "prior_report_cited_prefixes_unresolved": prior.get("report_cited_prefixes_unresolved"),
        "prior_report_sha_claims": prior.get("report_sha_claims"),
        "prior_api_manifest_file_count": prior.get("api_manifest_file_count"),
        "prior_chain_pack_pins": prior.get("prior_chain_pack_pins"),
        "prior_reused_totals": prior.get("reused_totals_recorded"),
        "prior_reused_group_totals": prior.get("reused_group_totals_recorded"),
        "prior_own_shims": prior.get("own_shims_recorded"),
        "prior_H4_recorded": {"preconditions": prior.get("prior_H4_preconditions"),
                              "mount_head": prior.get("prior_H4_mount_head"),
                              "item2_disposition": prior.get("prior_H4_item2_disposition")},
        "prior_O5_O6_recorded": {"O5": prior.get("prior_O5_recorded"),
                                 "O6": prior.get("prior_O6_recorded")},
    }


# --------------------------------------------------------------------------- #
# H3 - preserved artifacts of the resumed run 50174415589
# --------------------------------------------------------------------------- #
def h3_preserved_artifacts() -> dict:
    hyp_path = REPO / H_501744
    inst_path = REPO / I_501744
    reach_path = REPO / REACH_REL
    reach_inst = REPO / REACH_INSTRUMENT_REL
    diag_path = REPO / DIAG_REL
    api_dir = REPO / PRIOR_API_DIR_REL
    manifest_path = api_dir / "MANIFEST.json"
    manifest = load_json(manifest_path) if manifest_path.is_file() else {}
    manifest_pins = {n: sha(api_dir / n) == meta.get("sha256")
                     for n, meta in (manifest.get("files") or {}).items()}
    reach = load_json(reach_path) if reach_path.is_file() else {}
    static = reach.get("static") or {}
    summary = (reach.get("dynamic") or {}).get("summary") or {}
    bench = load_json(REPO / BENCH_REL) if (REPO / BENCH_REL).is_file() else {}
    engine = load_json(REPO / ENGINE_REL) if (REPO / ENGINE_REL).is_file() else {}
    baseline = load_json(REPO / BASELINE_REL) if (REPO / BASELINE_REL).is_file() else {}
    pins = {}
    for label, field in (("frozen_hypothesis", "frozen_hypothesis"),
                         ("freeze_record", "freeze_record"),
                         ("frozen_spec", "frozen_spec"),
                         ("frozen_label_rubric", "frozen_label_rubric")):
        block = bench.get(field) or {}
        pins[label] = bool(block.get("path") and block.get("sha256")
                           and sha(REPO / block["path"]) == block.get("sha256"))
    wrapper_inst = bench.get("wrapper_instrument") or {}
    wrapper_pin = bool(wrapper_inst.get("path")
                       and sha(REPO / wrapper_inst["path"])
                       == wrapper_inst.get("sha256_commit_time"))
    measurement_keys = ("verdict", "exit_code", "n_gates", "n_passed", "n_failed",
                        "n_reported", "failed_gates", "gates", "per_question",
                        "non_vacuity", "admissibility", "run_valid")
    equal_baseline = {k: bench.get(k) == baseline.get(k) for k in measurement_keys}
    engine_match = {
        "verdict_equal": engine.get("verdict") == bench.get("verdict"),
        "exit_equal": engine.get("exit_code") == bench.get("exit_code"),
        "gates_equal": engine.get("gates") == bench.get("gates"),
        "failed_gates_equal": engine.get("failed_gates") == bench.get("failed_gates"),
        "per_question_equal": engine.get("per_question") == bench.get("per_question"),
        "n_gates_equal": engine.get("n_gates") == bench.get("n_gates"),
    }
    # inherited-instrument static defect facts (diagnosis only, not edits)
    inst_src = inst_path.read_text(encoding="utf-8") if inst_path.is_file() else ""
    defects = {
        "c10_own_pack_key_absent_in_helper": (
            '"own_pack_pins"' not in inst_src[
                inst_src.find("def h2_pack_integrity"):inst_src.find("def h3_state_integrity")]
            and 'h2.get("own_pack_pins")' in inst_src),
        "c14_uses_guard_before_rc78_branch_key":
            'static") or {}).get("guard_before_rc78_branch")' in inst_src
            and 'guard_line_before_rc78_branch' in (reach.get("static") or {}),
        "o5_reads_top_level_annotations_count":
            'checkrun.get("annotations_count") == 4' in inst_src
            and "annotations_count" in ((load_json(REPO / P.API_DIR_REL / "checkrun_154700758029.json")
                                         if (REPO / P.API_DIR_REL / "checkrun_154700758029.json").is_file()
                                         else {}).get("output") or {}),
    }
    diag = load_json(diag_path) if diag_path.is_file() else {}
    checks = {
        "hypothesis_present_and_pinned": hyp_path.is_file()
            and (sha(hyp_path) or "").startswith("8718d874b1e7"),
        "instrument_present_and_pinned": inst_path.is_file()
            and (sha(inst_path) or "").startswith("471b2b1b61b1"),
        "reachability_instrument_present_and_pinned": reach_inst.is_file()
            and (sha(reach_inst) or "").startswith("6312e1e1ab38"),
        "reachability_record_pinned": reach_path.is_file()
            and (sha(reach_path) or "").startswith("c1e6754eeb92"),
        "reachability_all_checks_true": reach.get("all_checks_true") is True
            and reach.get("n_checks_true") == reach.get("n_checks") == 14,
        "reachability_static_guard_branch_facts": bool(
            static.get("n_occurrences_in_wrapper") == 1
            and static.get("single_emitter_in_control_plane") is True
            and static.get("guard_inside_rc0_branch") is True
            and static.get("guard_line_before_rc78_branch") is True),
        "reachability_dynamic_summary_all_true": bool(summary)
            and all(v is True for v in summary.values()),
        "reachability_reported_only_zero_network": bool(
            reach.get("reported_only") is True
            and reach.get("verdict_bearing") is False
            and reach.get("network_calls") == 0),
        "benchmark_schema_and_run": bench.get("schema")
            == "lex-evaluation-minimal-ca-falsify-benchmark/1"
            and str(bench.get("run_id")) == RESUMED,
        "benchmark_verdict_and_totals": bool(
            bench.get("verdict") == "PRODUCT_FALSIFIED"
            and bench.get("exit_code") == 1
            and bench.get("n_gates") == 18 and bench.get("n_passed") == 11
            and bench.get("n_failed") == 4 and bench.get("n_reported") == 3),
        "benchmark_frozen_pins_all_match": all(pins.values()),
        "benchmark_wrapper_instrument_pin": wrapper_pin,
        "benchmark_engine_record_consistent": all(engine_match.values()),
        "benchmark_measurements_equal_accepted_baseline": all(equal_baseline.values()),
        "benchmark_product_mount_head_recorded":
            bench.get("product_mount_head") == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
        "benchmark_input_drift_none": bench.get("input_drift") == []
            and bench.get("run_valid") is True,
        "benchmark_report_present": (REPO / BENCH_REPORT_REL).is_file(),
        "prior_api_manifest_pins_all_match": bool(manifest_pins)
            and all(manifest_pins.values()) and len(manifest.get("files") or {}) == 12,
        "diagnostic_output_preserved_and_pinned": diag_path.is_file()
            and (sha(diag_path) or "").startswith("a72b78724464"),
        "diagnostic_was_integrity_failure_exit_2": bool(
            diag.get("verdict") == "INTEGRITY_FAILURE" and diag.get("exit_code") == 2),
        "diagnostic_H1_H2_H3_all_pass": bool(
            (diag.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (diag.get("H2_pack_integrity") or {}).get("all_pass") is True
            and (diag.get("H3_state_integrity") or {}).get("all_pass") is True),
        "diagnostic_failed_controls_recorded": diag.get("failed_controls")
            == ["C6_this_run_freeze_pins", "C10_prior_50165849789_pack_unmodified",
                "C14_reachability_record_pinned", "C15_o5_orchestration_recorded"],
        "inherited_instrument_defects_identified": all(defects.values()),
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "pins": {
            "hypothesis_sha256": sha(hyp_path),
            "instrument_sha256": sha(inst_path),
            "reachability_instrument_sha256": sha(reach_inst),
            "reachability_record_sha256": sha(reach_path),
            "api_manifest_sha256": sha(manifest_path),
            "diagnostic_output_sha256": sha(diag_path),
        },
        "reachability": {
            "n_checks_true": reach.get("n_checks_true"), "n_checks": reach.get("n_checks"),
            "static": {k: static.get(k) for k in
                       ("n_occurrences_in_wrapper", "single_emitter_in_control_plane",
                        "guard_inside_rc0_branch", "guard_line_before_rc78_branch")},
            "dynamic_summary": summary,
            "claim_ceiling": reach.get("claim_ceiling"),
        },
        "benchmark": {
            "verdict": bench.get("verdict"), "exit_code": bench.get("exit_code"),
            "n_gates": bench.get("n_gates"), "n_passed": bench.get("n_passed"),
            "n_failed": bench.get("n_failed"), "n_reported": bench.get("n_reported"),
            "frozen_pins": pins, "wrapper_pin": wrapper_pin,
            "engine_match": engine_match,
            "measurements_equal_accepted_baseline": equal_baseline,
            "product_mount_head": bench.get("product_mount_head"),
            "baseline_record": BASELINE_REL,
            "claim": ("the 50174415589 wrapper+engine records reproduce accepted run "
                      "40237863325 on every measurement-bearing field on the same packet "
                      "of record; this is a verified replication of a standing falsification "
                      "record, NOT a new falsification and NOT a bar movement"),
        },
        "api_manifest_file_count": len(manifest.get("files") or {}),
        "api_manifest_pins": manifest_pins,
        "inherited_instrument_defects_recorded_not_edited": defects,
        "diagnostic_inherited_verifier": {
            "path": DIAG_REL, "sha256": sha(diag_path),
            "verdict": diag.get("verdict"), "exit_code": diag.get("exit_code"),
            "failed_controls": diag.get("failed_controls"),
            "note": ("pre-freeze diagnostic execution of the inherited 50174415589 "
                     "instrument, preserved; its H1/H2/H3 all_pass true and H2 confirms the "
                     "50165849789 pack; C10/C14/C15 failures are missing freeze/state plus "
                     "two instrument self-check defects, not a defect of the prior pack"),
        },
    }


# --------------------------------------------------------------------------- #
# H4 - v68 item-(2) precondition on current accepted mount
# --------------------------------------------------------------------------- #
def h4_precondition_now(hyp488: dict, prior_h4_recorded: dict) -> dict:
    if not MOUNT.is_dir():
        return {"skipped": True, "reason": f"product mount absent: {MOUNT}",
                "mount": str(MOUNT), "preconditions": None,
                "item2_disposition": "NOT_MEASURED_MOUNT_ABSENT",
                "agrees_with_prior_pack": None}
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
        "mount_head_matches_prior_recorded": mount_head == prior_h4_recorded.get("mount_head"),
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
        "agrees_with_prior_pack": preconditions == prior_h4_recorded.get("preconditions"),
    }


# --------------------------------------------------------------------------- #
# API capture helpers
# --------------------------------------------------------------------------- #
def _api(name: str, directory: str = API_DIR_REL) -> dict | None:
    p = REPO / directory / name
    return load_json(p) if p.is_file() else None


def _job(jobs: dict, name: str) -> dict:
    for j in (jobs or {}).get("jobs", []):
        if j.get("name") == name:
            return j
    return {}


def _step(job: dict, name: str) -> dict:
    for s in job.get("steps", []):
        if s.get("name") == name:
            return s
    return {}


def _step_names(job: dict, conclusion: str) -> list[str]:
    return [s.get("name") for s in job.get("steps", []) if s.get("conclusion") == conclusion]


def _duration_s(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    try:
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        return (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds()
    except Exception:
        return None


def _http_status(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    if not p.is_file():
        return None
    first = p.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
    m = re.search(r"\s(\d{3})\s*$", first[0]) if first else None
    return m.group(1) if m else None


# --------------------------------------------------------------------------- #
# O5 - orchestration evidence for resumed run 50174415589 (reported only)
# --------------------------------------------------------------------------- #
def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {name: sha(REPO / API_DIR_REL / name) == meta.get("sha256")
                  for name, meta in (manifest.get("files") or {}).items()}
    run = _api(f"run_{RESUMED}.json") or {}
    jobs = _api(f"jobs_{RESUMED}.json") or {}
    team, audit = _job(jobs, "team"), _job(jobs, "audit")
    checkrun_team = _api("checkrun_team_154730670371.json") or {}
    checkrun_audit = _api("checkrun_audit_154753682387.json") or {}
    team_ann = load_json(REPO / API_DIR_REL /
                         "annotations_team_job_154730670371_run_50174415589.json") \
        if (REPO / API_DIR_REL / "annotations_team_job_154730670371_run_50174415589.json").is_file() else []
    audit_ann = load_json(REPO / API_DIR_REL /
                          "annotations_audit_job_154753682387_run_50174415589.json") \
        if (REPO / API_DIR_REL / "annotations_audit_job_154753682387_run_50174415589.json").is_file() else []
    team_msgs = [a.get("message") for a in team_ann]
    audit_msgs = [a.get("message") for a in audit_ann]
    audit_step = _step(audit, "Independent audit")
    audit_duration = _duration_s(audit_step.get("started_at"), audit_step.get("completed_at"))
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "manifest_has_14_pinned_captures": len(manifest.get("files") or {}) == 14,
        "run_concluded_failure": run.get("conclusion") == "failure",
        "run_head_sha_recorded": run.get("head_sha") == "cfdb21034d738a1663f39f8f1937c91497acd5a1",
        "team_job_succeeded": team.get("conclusion") == "success",
        "team_all_steps_succeeded": bool(team.get("steps"))
            and all(s.get("conclusion") == "success" for s in team.get("steps", [])),
        "team_run_lane_cycle_succeeded":
            _step(team, "Run lane cycle").get("conclusion") == "success",
        "team_state_validate_step_succeeded":
            _step(team, "Validate active MVP producer state").get("conclusion") == "success",
        "team_write_scope_step_succeeded":
            _step(team, "Enforce lane write scope").get("conclusion") == "success",
        "team_persist_snapshot_succeeded":
            _step(team, "Persist team snapshot").get("conclusion") == "success",
        "audit_job_failed": audit.get("conclusion") == "failure",
        "audit_failed_only_at_independent_audit":
            _step_names(audit, "failure") == ["Independent audit"],
        "audit_independent_step_duration_recorded":
            audit_duration is not None and 0 < audit_duration <= 120,
        "audit_scope_and_gate_skipped":
            _step(audit, "Enforce audit scope and read gate").get("conclusion") == "skipped",
        "audit_persist_skipped":
            _step(audit, "Persist audit snapshot").get("conclusion") == "skipped",
        "integrate_skipped": _job(jobs, "integrate").get("conclusion") == "skipped",
        "resilience_succeeded": _job(jobs, "resilience").get("conclusion") == "success",
        "audit_checkrun_single_exit_1_annotation": len(audit_ann) == 1
            and audit_msgs == ["Process completed with exit code 1."],
        "audit_checkrun_captured_one_annotation":
            ((checkrun_audit.get("output") or {}).get("annotations_count") == 1
             and checkrun_audit.get("id") == audit.get("id")),
        "team_checkrun_captured_two_warning_annotations":
            (checkrun_team.get("output") or {}).get("annotations_count") == 2
            and checkrun_team.get("id") == team.get("id")
            and len(team_msgs) == 2
            and all(a.get("annotation_level") == "warning" for a in team_ann),
        "team_annotation_model_auth_warning_present":
            any(str(m or "").startswith("LEX_MODEL_AUTH_FAILURE") for m in team_msgs),
        "team_annotation_model_rotate_warning_present":
            any(str(m or "").startswith("LEX_MODEL_ROTATE") for m in team_msgs),
        "job_logs_http_403_audit":
            _http_status(f"job_logs_{RESUMED}_audit_http_headers.txt") == "403",
        "job_logs_http_403_team":
            _http_status(f"job_logs_{RESUMED}_team_http_headers.txt") == "403",
        "snapshot_has_no_audit_ref_in_h1": h1["origin_audit_ref_local"] is None
            and h1["remote_audit_ref_present_in_capture"] is False,
        "lab_evaluation_unmoved_in_h1": h1["origin_lab_evaluation_ref"] == PREDECESSOR_HEAD,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "evidence_manifest_captured_at": manifest.get("captured_at_utc"),
        "evidence_file_pins": pin_checks,
        "run": {k: run.get(k) for k in ("id", "conclusion", "status", "head_sha", "display_title")},
        "jobs": {n: {"id": _job(jobs, n).get("id"), "conclusion": _job(jobs, n).get("conclusion"),
                     "failed_steps": _step_names(_job(jobs, n), "failure"),
                     "skipped_steps": _step_names(_job(jobs, n), "skipped")}
                 for n in ("team", "audit", "resilience", "integrate")},
        "audit_failed_step": {"name": audit_step.get("name"),
                              "conclusion": audit_step.get("conclusion"),
                              "started_at": audit_step.get("started_at"),
                              "completed_at": audit_step.get("completed_at"),
                              "duration_s": audit_duration},
        "team_annotations": team_ann,
        "audit_annotations": audit_ann,
        "checkruns": {
            "team": {"id": checkrun_team.get("id"), "conclusion": checkrun_team.get("conclusion"),
                     "annotations_count": (checkrun_team.get("output") or {}).get("annotations_count")},
            "audit": {"id": checkrun_audit.get("id"), "conclusion": checkrun_audit.get("conclusion"),
                      "annotations_count": (checkrun_audit.get("output") or {}).get("annotations_count")},
        },
        "job_logs_http_status": {"audit": _http_status(
            f"job_logs_{RESUMED}_audit_http_headers.txt"), "team": _http_status(
            f"job_logs_{RESUMED}_team_http_headers.txt")},
        "statement": (
            "Run 50174415589's TEAM job SUCCEEDED (all steps, including 'Run lane cycle', "
            "'Validate active MVP producer state', 'Enforce lane write scope' and 'Persist "
            "team snapshot') and persisted commit 1bc3682e, but the persisted snapshot is a "
            "partial pack whose committed state still stamps 50165849789. Its AUDIT job "
            "FAILED only at the 'Independent audit' step (16s) with check-run annotation "
            "'Process completed with exit code 1.'; gate-reader/persist steps and integrate "
            "were skipped, resilience succeeded and dispatched this resume run. No gate file "
            "or audit ref exists, origin/lab/evaluation is unmoved at 84ad0cee. Both job-log "
            "endpoints return HTTP 403 unauthenticated, so the exact production audit error "
            "is NOT asserted. Same mode-C audit-leg signature as the prior chain; NOT a "
            "verdict on snapshot content."),
    }


# --------------------------------------------------------------------------- #
# O6 - failure modes, inherited diagnostics, reachability (reported only)
# --------------------------------------------------------------------------- #
def o6_failure_mode_and_diagnostics(h1: dict, o5: dict) -> dict:
    reach_path = REPO / REACH_REL
    reach = load_json(reach_path) if reach_path.is_file() else {}
    reach_critical = {
        "guard_inside_rc0_branch": (reach.get("static") or {}).get("guard_inside_rc0_branch") is True,
        "guard_line_before_rc78_branch": (reach.get("static") or {}).get("guard_line_before_rc78_branch") is True,
        "n_occurrences_in_wrapper_is_1": (reach.get("static") or {}).get("n_occurrences_in_wrapper") == 1,
        "single_emitter_in_control_plane": (reach.get("static") or {}).get("single_emitter_in_control_plane") is True,
    }
    # historical failure modes re-counted from prior pinned captures
    prior_ann_dir = REPO / P.PRIOR_API_DIR_REL
    def _prior_team_annotations() -> list[dict]:
        out = []
        for p in sorted(prior_ann_dir.glob("annotations_team_*_run_*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    out += data
            except Exception:
                continue
        return out
    prior_msgs = _prior_team_annotations()
    mode_a = [m for m in prior_msgs if m.get("message") == MODE_A_ANNOTATION]
    mode_b = [m for m in prior_msgs if str(m.get("message", "")).startswith(MODE_B_ANNOTATION_PREFIX)]
    prior_audit = []
    for p in sorted(prior_ann_dir.glob("annotations_audit_*_run_*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            prior_audit.append([a.get("message") for a in data])
        except Exception:
            prior_audit.append([])
    prior_all_exit_1 = bool(prior_audit) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in prior_audit)
    current_audit_msgs = [a.get("message") for a in o5.get("audit_annotations") or []]
    current_exit_1_only = current_audit_msgs == [AUDIT_STEP_EXIT_1]
    diag = load_json(REPO / DIAG_REL) if (REPO / DIAG_REL).is_file() else {}
    checks = {
        "reachability_record_present_even_though_verifier_key_was_wrong":
            reach_path.is_file() and all(reach_critical.values()),
        "reachability_all_checks_true": reach.get("all_checks_true") is True
            and reach.get("n_checks_true") == reach.get("n_checks") == 14,
        "reachability_reported_only": reach.get("reported_only") is True
            and reach.get("verdict_bearing") is False,
        "reachability_zero_network_calls": reach.get("network_calls") == 0,
        "mode_a_exit76_annotations_recount_8": len(mode_a) == 8,
        "mode_b_exit78_annotations_recount_1": len(mode_b) == 1,
        "prior_audit_exit1_samples_all_bare": prior_all_exit_1,
        "prior_audit_exit1_sample_count_3": len(prior_audit) == 3,
        "current_audit_exit1_only": current_exit_1_only,
        "audit_exit1_total_samples_4": len(prior_audit) + (1 if current_exit_1_only else 0) == 4,
        "inherited_diagnostic_preserved": bool(
            diag.get("verdict") == "INTEGRITY_FAILURE" and diag.get("exit_code") == 2),
        "inherited_diagnostic_H2_all_pass": (diag.get("H2_pack_integrity") or {}).get("all_pass") is True,
        "inherited_diagnostic_failed_controls_exact": diag.get("failed_controls")
            == ["C6_this_run_freeze_pins", "C10_prior_50165849789_pack_unmodified",
                "C14_reachability_record_pinned", "C15_o5_orchestration_recorded"],
        "production_logs_not_retrievable_unauthenticated": bool(
            o5.get("job_logs_http_status") == {"audit": "403", "team": "403"}),
        "quantum_ledger_rule_source_present": (REPO / LEDGER_HYP_REL).is_file(),
        "resumed_run_not_in_ledger_frozen_population": str(RESUMED) not in [
            str(x) for x in ((load_json(REPO / LEDGER_HYP_REL).get("population_frozen") or {})
                             .get("run_ids") or [])],
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "reachability_critical_facts": reach_critical,
        "reachability_claim_ceiling": reach.get("claim_ceiling"),
        "mode_A_exit76_model_health": {"n_annotations_recounted": len(mode_a),
                                       "source": "prior pinned captures"},
        "mode_B_exit78_quantum": {"n_annotations_recounted": len(mode_b),
                                  "source": "prior pinned captures"},
        "mode_C_audit_exit1": {"prior_samples": len(prior_audit),
                               "prior_all_bare_exit1": prior_all_exit_1,
                               "current_run_annotation": current_audit_msgs,
                               "total_samples_including_current": len(prior_audit) + 1},
        "inherited_instrument_diagnostic": {
            "path": DIAG_REL, "verdict": diag.get("verdict"),
            "exit_code": diag.get("exit_code"),
            "failed_controls": diag.get("failed_controls"),
            "O5_failed": [k for k, v in ((diag.get("O5_orchestration_evidence_reported_only") or {})
                                         .get("checks") or {}).items() if v is not True],
            "O6_failed": [k for k, v in ((diag.get("O6_failure_mode_and_reachability_reported_only") or {})
                                         .get("checks") or {}).items() if v is not True],
        },
        "statement": (
            "The current audit leg reproduces mode C: team job success with persisted delta, "
            "audit job failure only at the 'Independent audit' agent step with a single bare "
            "'Process completed with exit code 1.' annotation, gate/persist/integrate skipped, "
            "resilience success. Historical witness counts from pinned prior captures: mode A "
            f"exit-76 {len(mode_a)} annotations, mode B exit-78 {len(mode_b)} run, mode C "
            f"bare exit-1 {len(prior_audit)} prior files plus the current 1 = 4. The inherited "
            "50174415589 verifier diagnostic failed at C6/C10/C14/C15: no freeze/test/state "
            "existed, and its own helper reads a missing own_pack_pins field, a misnamed "
            "reachability key and top-level check-run annotations_count (which lives under "
            "output). Those are recorded as defects of the unexecuted inherited instrument; "
            "the prior 50165849789 pack itself passed H2 and the 50174415589 reachability "
            "record is 14/14 true. Production log lines remain unavailable (HTTP 403)."),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(h1: dict, h2: dict, h3: dict, h4: dict, o5: dict, o6: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    mount_present = MOUNT.is_dir()
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1}
            and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token",
                                    f"TOKEN_ABSENT_{RUN_ID}") == [],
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
        "C5_this_run_freeze_pins": {
            "holds": (sha(REPO / HYP_REL) == (freeze.get("hypothesis") or {}).get("sha256")
                      and sha(Path(__file__).resolve()) == (freeze.get("instrument") or {}).get("sha256")
                      and sha(REPO / TEST_REL) == (freeze.get("test") or {}).get("sha256")
                      and sha(REPO / API_DIR_REL / "MANIFEST.json")
                      == freeze.get("orchestration_evidence_manifest_sha256")
                      and sha(REPO / REACH_REL)
                      == freeze.get("reachability_record_sha256")
                      and sha(REPO / H_501744)
                      == freeze.get("prior_501744_hypothesis_sha256")
                      and sha(REPO / I_501744)
                      == freeze.get("prior_501744_instrument_sha256")),
            "detail": {
                "hypothesis_sha256": sha(REPO / HYP_REL),
                "frozen_hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
                "instrument_sha256": sha(Path(__file__).resolve()),
                "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
                "test_sha256": sha(REPO / TEST_REL),
                "frozen_test_sha256": (freeze.get("test") or {}).get("sha256"),
                "manifest_sha256": sha(REPO / API_DIR_REL / "MANIFEST.json"),
                "frozen_manifest_sha256": freeze.get("orchestration_evidence_manifest_sha256"),
                "reachability_sha256": sha(REPO / REACH_REL),
                "frozen_reachability_sha256": freeze.get("reachability_record_sha256")}},
        "C6_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)",
                src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe"},
        "C7_mount_head_git_resolved": {
            "holds": (h4.get("mount_head") is not None if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": h4.get("mount_head")},
        "C8_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == 1bc3682e, subject names 50174415589, lab unmoved at 84ad0cee, "
                      "no audit ref, snapshot state still stamps 50165849789, missing pack files absent"},
        "C9_prior_50165849789_pack_unmodified": {
            "holds": h2["all_pass"],
            "detail": {"prior_h2_all_pass": h2["prior_h2_all_pass"],
                       "prior_verification_sha256": h2["prior_verification_sha256"],
                       "prior_report_cited_prefixes": h2["prior_report_cited_prefixes_count"]}},
        "C10_preserved_501744_artifacts_pinned": {
            "holds": h3["all_pass"],
            "detail": {"pins": h3["pins"],
                       "benchmark_equal_baseline": all(
                           h3["benchmark"]["measurements_equal_accepted_baseline"].values()),
                       "reachability_n_checks_true": h3["reachability"]["n_checks_true"]}},
        "C11_O5_orchestration_reported_all_true": {
            "holds": o5["n_checks_true"] == o5["n_checks"],
            "detail": f"{o5['n_checks_true']}/{o5['n_checks']} reported-only checks true"},
        "C12_state_integrity": {
            "holds": h3.get("state_all_pass") is True,
            "detail": "both state files, mandatory fields, refs, posture"},
        "C13_O6_diagnostics_reported_all_true": {
            "holds": o6["n_checks_true"] == o6["n_checks"],
            "detail": f"{o6['n_checks_true']}/{o6['n_checks']} reported-only checks true"},
    }




# --------------------------------------------------------------------------- #
# H3b - state integrity (assigned into H3 result by run)
# --------------------------------------------------------------------------- #
def h_state_integrity() -> dict:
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
            "accepted_run_id_not_advanced_to_this_run": d.get("accepted_run_id") == 40258497460,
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
            "resumed_run_id": d.get("resumed_run_id"),
            "posture": {k: d.get(k) for k in posture_keys if k in d},
        }
    return {"files": out, "all_pass": all_pass}


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #
def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_prior_pack_integrity()
    h3 = h3_preserved_artifacts()
    state = h_state_integrity()
    h3["state_integrity"] = state
    h3["state_all_pass"] = state["all_pass"]
    h4 = h4_precondition_now(hyp488, h2["prior_H4_recorded"])
    o5 = o5_orchestration_evidence(h1)
    o6 = o6_failure_mode_and_diagnostics(h1, o5)
    ctrl = controls(h1, h2, h3, h4, o5, o6)
    failed = [k for k, v in ctrl.items() if v.get("holds") is False]
    not_applicable = [k for k, v in ctrl.items() if v.get("holds") is None]
    integrity_ok = (not failed and h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    verdict = VERDICT_PASS if integrity_ok else "INTEGRITY_FAILURE"
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha(REPO / FREEZE_REL)},
        "instrument": {"path": INSTRUMENT_REL, "sha256": sha(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "H2_prior_50165849789_pack_integrity": h2,
        "H3_50174415589_preserved_artifacts": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "O6_failure_mode_and_diagnostics_reported_only": o6,
        "controls": ctrl, "failed_controls": failed,
        "not_applicable_controls": not_applicable,
        "benchmark_reexecuted": False, "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls_by_instrument": 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            "The persisted 50174415589 snapshot is verified from committed bytes: its durable "
            "partial delta, the intact prior 50165849789 pack, its pinned reachability and "
            "benchmark-replication artifacts, and its orchestration diagnosis. The source "
            "snapshot's missing freeze/test/verification/state-update/report layer and stale "
            "state stamp are recorded as validation gaps of the resumed snapshot and are "
            "completed only in this run's own namespace/state. The benchmark record is a "
            "replication of accepted 40237863325 on the same packet, not a new falsification. "
            "No product-quality, serve, label-soundness or human-gate claim; production log "
            "lines and annotation origin are not asserted (HTTP 403)."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict, "exit_code": record["exit_code"],
        "H1_all_pass": h1["all_pass"],
        "H2_all_pass": h2["all_pass"], "H3_all_pass": h3["all_pass"],
        "H1_failed": [k for k, v in h1["checks"].items() if v is not True],
        "H2_failed": [k for k, v in h2["checks"].items() if v is not True],
        "H3_failed": [k for k, v in h3["checks"].items() if v is not True],
        "state_all_pass": state["all_pass"],
        "H4_preconditions": h4.get("preconditions"),
        "H4_item2_disposition": h4.get("item2_disposition"),
        "H4_agrees_with_prior": h4.get("agrees_with_prior_pack"),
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
