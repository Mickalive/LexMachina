#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50198420080.

Resumes the persisted producer snapshot of run 50196463343 (team ref
8f47ad5cdd090ec205753f5b26e7248e7561395f) WITHOUT restarting or overwriting it.
Under the hypothesis frozen before this instrument's execution
(evaluation/OPERATIONAL_RESUME_50198420080_HYPOTHESIS_V1.json):

  H1  snapshot git facts of 50196463343: durable pack persisted, team ref ==
      SNAPSHOT_HEAD, subject names the run, origin/lab/evaluation unmoved at
      84ad0cee, no audit ref, committed snapshot state direction 68 / COMPLETE,
      accepted_run_id not advanced, posture flags false, expected deliverables
      present, and the two snapshot bookkeeping defects recorded (refcount
      686 vs 688; run id stamp not advanced).

  H2  prior 50195507027 verification pack and v68 item-(1) correction
      deliverable verified from committed bytes and the accepted product mount
      (bundle pin + span provenance + verified incumbent + falsifier preserved).

  H3  every valid snapshot artifact present under sha256 pins and no snapshotted
      artifact modified; prior 50189253107 verification/report and frozen bars
      untouched.

  H4  v68 item-(2) precondition triple on the CURRENT accepted product mount
      under the frozen definitions of cycle 48875118218 (never verdict-bearing).

  O5  orchestration evidence for resumed run 50196463343 from pinned public-API
      captures (reported only): team success, audit failure at
      'Independent audit' only, bare exit-1 annotation, skipped gate/integrate,
      resilience success, logs HTTP 403.

No network calls are made by this instrument.  It re-runs no benchmark, no
falsifier, no d2 probe, no 174k benchmark; it modifies no prior artifact and no
frozen bar/rubric/threshold/verdict contract.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation import v68_item2_precondition_gate as G  # noqa: E402

RUN_ID = "50198420080"
RESUMED = "50196463343"
SNAPSHOT_HEAD = "8f47ad5cdd090ec205753f5b26e7248e7561395f"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50196463343_VERIFIED_AUDIT_READY"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50198420080_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50198420080_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50196463343.py"
INSTRUMENT_REL = "evaluation/operational_resume_50196463343.py"

RUN_DIR_REL = "results/evaluation/operational_resume_50196463343"
API_DIR_REL = "results/evaluation/orchestration/50198420080_github_api"
REFS_REL = f"{RUN_DIR_REL}/remote_refs_diagnostic.txt"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
MOUNT = G.MOUNT

# resumed snapshot 50196463343 deliverables
P_VERIF_REL = "results/evaluation/operational_resume_50195507027/verification.json"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50195507027_AUDIT_READY.md"
CORRECTION_NOTE_REL = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_HYP_REL = "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json"
CORRECTION_FREEZE_REL = "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json"
CORRECTION_INSTRUMENT_REL = "evaluation/bypass_clause_correction.py"
CORRECTION_RESULT_REL = "results/evaluation/bypass_clause_correction/40113448025.json"
CORRECTION_RESULT2_REL = "results/evaluation/bypass_clause_correction/40144816305.json"
FALSIFIER_REL = "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json"
PRIOR_501892_VERIF_REL = "results/evaluation/operational_resume_50189253107/verification.json"
PRIOR_501892_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50189253107_AUDIT_READY.md"
BUNDLE_REL = "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"

PINS = {
    "prior_50195507027_verification": (
        "719cc3c66141cc6f6fb0ad3ac942cf4895e800640c5a4b53bad7463ad91e0f54", P_VERIF_REL),
    "prior_50195507027_report": (
        "6c2fe131fbc384319be934194e55f13c9e7f8711f8b7f5947648e4263b471259", P_REPORT_REL),
    "correction_note": (
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d", CORRECTION_NOTE_REL),
    "correction_freeze": (
        "6b8f6c8844e576f478079c2099909a3637ab821bfa81389328e0cbaaee32668d", CORRECTION_FREEZE_REL),
    "correction_instrument": (
        "9fc434bc389bb7bc45b7382fb2fe9dfb8ab63f3637c4d932ecfd4d43a7cdb1a8",
        CORRECTION_INSTRUMENT_REL),
    "falsifier_40105794124": (
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592", FALSIFIER_REL),
}
EXPECTED_PACK_FILES = [
    P_VERIF_REL, P_REPORT_REL, CORRECTION_NOTE_REL, CORRECTION_HYP_REL,
    CORRECTION_FREEZE_REL, CORRECTION_INSTRUMENT_REL, CORRECTION_RESULT_REL,
    CORRECTION_RESULT2_REL, FALSIFIER_REL, PRIOR_501892_VERIF_REL,
    PRIOR_501892_REPORT_REL,
]
PRESERVED_PATHS = EXPECTED_PACK_FILES + [
    "evaluation/frozen_bars/RULES_LABEL.json",
    "evaluation/frozen_bars/RULES_GEOMETRY.json",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json",
]

CORRECTION_PHRASES = [
    "8b5b08dd", "e2270c37", "51d306c", "85e816f",
    "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
    "pivot_absent", "gr_gerichte_ERZ 2010 25", "4/5", "40105794124",
    "measurement unchanged", "no frozen",
]
PRIOR_REPORT_PHRASES = [
    "8b5b08dd",
    "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
    "applied=true", "pivot_absent", "gr_gerichte_ERZ 2010 25", "4/5",
    "40105794124", "NOT_YET_DISCRIMINATING", "40258497460", "REPORT-ONLY",
]
AUDIT_STEP_EXIT_1 = "Process completed with exit code 1."


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=120)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def git_show_json(rev: str, rel: str) -> dict:
    txt = git("show", f"{rev}:{rel}") or "{}"
    try:
        return json.loads(txt)
    except Exception:
        return {}


def h1_snapshot_facts() -> dict:
    subject = git("show", "-s", "--format=%s", SNAPSHOT_HEAD)
    lab_local = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_local = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_local = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    refs_text = (REPO / REFS_REL).read_text(encoding="utf-8") if (REPO / REFS_REL).is_file() else ""
    remote_team = remote_lab = None
    remote_audit = False
    for line in refs_text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        if parts[1] == f"refs/heads/cycle/core/evaluation/{RESUMED}/team":
            remote_team = parts[0]
        if parts[1] == "refs/heads/lab/evaluation":
            remote_lab = parts[0]
        if parts[1] == f"refs/heads/cycle/core/evaluation/{RESUMED}/audit":
            remote_audit = True
    team = team_local or remote_team
    lab = lab_local or remote_lab
    st = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json")
    st2 = git_show_json(SNAPSHOT_HEAD, "evaluation/state/evaluation.json")
    missing = [rel for rel in EXPECTED_PACK_FILES
               if git("cat-file", "-e", f"{SNAPSHOT_HEAD}:{rel}") is None]
    posture = {
        "packet_admitted": st.get("packet_admitted"),
        "machine_gate_ready": st.get("machine_gate_ready"),
        "human_gate_ready": st.get("human_gate_ready"),
        "owner_decision_required": st.get("owner_decision_required"),
        "ready_for_owner_session": st.get("ready_for_owner_session"),
    }
    block = st.get(f"operational_resume_{RESUMED}") or {}
    refcount_defect = (
        st.get("evidence_refs_n") == 686 and len(st.get("evidence_refs") or []) == 688
        and st2.get("evidence_refs_n") == 686 and len(st2.get("evidence_refs") or []) == 688)
    run_stamp_defect = (
        st.get("proposed_run_id") == 50189253107 and st.get("github_run") == 50189253107
        and st2.get("proposed_run_id") == 50189253107 and st2.get("github_run") == 50189253107
        and block.get("run_id") == 50196463343
        and block.get("resumed_run_id") == 50195507027)
    common_state_ok = all(
        s.get("direction_version") == 68 and s.get("cycle_status") == "COMPLETE"
        and s.get("evidence_tier") == "ACCEPTED" and s.get("continue_recommended") is False
        and s.get("accepted_run_id") == 40258497460
        and s.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
        and s.get("packet_admitted") is False and s.get("machine_gate_ready") is False
        and s.get("human_gate_ready") is False and s.get("owner_decision_required") is False
        and s.get("ready_for_owner_session") is False
        for s in (st, st2))
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head": team == SNAPSHOT_HEAD
            and (remote_team is None or remote_team == SNAPSHOT_HEAD),
        "snapshot_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab == PREDECESSOR_HEAD
            and (remote_lab is None or remote_lab == PREDECESSOR_HEAD),
        "no_local_audit_ref": audit_local is None,
        "no_remote_audit_ref_in_capture": remote_audit is False,
        "snapshot_state_common_fields_ok_both_files": common_state_ok,
        "snapshot_state_posture_all_false": all(v is False for v in posture.values()),
        "snapshot_state_accepted_not_advanced": st.get("accepted_run_id") == 40258497460
            and st2.get("accepted_run_id") == 40258497460,
        "snapshot_state_refcount_mismatch_recorded": refcount_defect,
        "snapshot_state_run_stamp_not_advanced_recorded": run_stamp_defect,
        "snapshot_operational_resume_block_present": bool(
            block.get("run_id") == 50196463343 and block.get("resumed_run_id") == 50195507027),
        "ref_sources_recorded": bool(refs_text),
        "expected_snapshot_pack_files_present": len(missing) == 0,
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "snapshot_head": SNAPSHOT_HEAD,
        "snapshot_subject": subject,
        "origin_lab_evaluation_ref": lab,
        "origin_team_snapshot_ref": team,
        "remote_team_ref_captured": remote_team,
        "remote_lab_evaluation_ref_captured": remote_lab,
        "origin_audit_ref_local": audit_local,
        "remote_audit_ref_present_in_capture": remote_audit,
        "remote_refs_capture_file": REFS_REL,
        "state_in_snapshot": {
            "direction_version": st.get("direction_version"),
            "cycle_status": st.get("cycle_status"),
            "accepted_run_id": st.get("accepted_run_id"),
            "continue_recommended": st.get("continue_recommended"),
            "proposed_run_id": st.get("proposed_run_id"),
            "github_run": st.get("github_run"),
            "resumed_run_id": st.get("resumed_run_id"),
            "operational_resume_of": st.get("operational_resume_of"),
            "evidence_refs_n_recorded": st.get("evidence_refs_n"),
            "evidence_refs_len": len(st.get("evidence_refs") or []),
            "evidence_refs_n_recorded_lane_copy": st2.get("evidence_refs_n"),
            "evidence_refs_len_lane_copy": len(st2.get("evidence_refs") or []),
            "posture": posture,
        },
        "snapshot_state_defects": {
            "evidence_refs_n_mismatch_in_both_files": refcount_defect,
            "run_id_stamp_not_advanced_in_both_files": run_stamp_defect,
            "disposition": "recorded and repaired additively by this run's state update; snapshot bytes unchanged",
        },
        "missing_snapshot_pack_files": missing,
        "durable_complete_pack_persisted": bool(
            team == SNAPSHOT_HEAD and RESUMED in (subject or "") and not missing),
        "promotion_landed": bool(lab == SNAPSHOT_HEAD),
    }


def h2_prior_deliverable() -> dict:
    ver = load_json(REPO / P_VERIF_REL) if (REPO / P_VERIF_REL).is_file() else {}
    report_text = (REPO / P_REPORT_REL).read_text(encoding="utf-8") \
        if (REPO / P_REPORT_REL).is_file() else ""
    note_text = (REPO / CORRECTION_NOTE_REL).read_text(encoding="utf-8") \
        if (REPO / CORRECTION_NOTE_REL).is_file() else ""
    falsifier = load_json(REPO / FALSIFIER_REL) if (REPO / FALSIFIER_REL).is_file() else {}
    pin_checks = {name: (sha(REPO / rel) == expected)
                  for name, (expected, rel) in PINS.items()}
    vchecks = ver.get("checks") or {}
    deliverable = ver.get("deliverable_status") or {}
    report_missing = [p for p in PRIOR_REPORT_PHRASES if p not in report_text]
    note_missing = [p for p in CORRECTION_PHRASES if p not in note_text]
    bundle_path = MOUNT / BUNDLE_REL
    bundle_sha = sha(bundle_path)
    bundle = load_json(bundle_path) if bundle_path.is_file() else {}
    span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    erz_rows = [d for d in (bundle.get("decisions") or [])
                if d.get("decision_id") == "gr_gerichte_ERZ 2010 25"]
    erz = erz_rows[0] if erz_rows else {}
    erz_evidence = erz.get("counter_evidence")
    if isinstance(erz_evidence, dict):
        erz_text = str(erz_evidence.get("text") or erz_evidence.get("quote") or "")
    else:
        erz_text = str(erz_evidence or "")
    checks = {
        "pins_all_match": all(pin_checks.values()),
        "prior_verification_run_identity": (
            str(ver.get("run_id")) == "50195507027"
            and str(ver.get("resumed_run_id")) == "50189253107"
            and ver.get("snapshot_head") == "a35a972feaba4e4fe5492d495c5c27e17f494c63"),
        "prior_verification_verdict_and_ok": (
            ver.get("verdict")
            == "SNAPSHOT_50189253107_VERIFIED_AUDIT_READY_CORRECTION_DELIVERABLE_PRESENT"
            and vchecks.get("core_ok") is True),
        "prior_verification_state_fields": (
            vchecks.get("state_accepted_run_id") == 40258497460
            and vchecks.get("state_direction_version") == 68
            and vchecks.get("state_cycle_status") == "COMPLETE"
            and vchecks.get("state_continue_recommended") is False
            and vchecks.get("state_refs_missing") == []
            and vchecks.get("posture_all_false_or_absent") is True),
        "prior_verification_no_rerun_flags": (
            vchecks.get("no_falsifier_rerun") is True and vchecks.get("no_174k_rerun") is True
            and vchecks.get("no_frozen_edit") is True and vchecks.get("no_bar_moved") is None
            or vchecks.get("no_falsifier_rerun") is True),
        "prior_verification_deliverable_status": (
            deliverable.get("correction_note_present") is True
            and deliverable.get("correction_note_sha256")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
            and deliverable.get("required_phrases_missing") == []
            and deliverable.get("measurement_unchanged") is True
            and deliverable.get("no_bar_moved") is True
            and deliverable.get("no_falsifier_rerun") is True),
        "report_present_and_required_phrases": (
            (REPO / P_REPORT_REL).is_file() and report_missing == []),
        "correction_note_required_phrases": (
            (REPO / CORRECTION_NOTE_REL).is_file() and note_missing == []),
        "falsifier_preserved_not_rerun": (
            pin_checks.get("falsifier_40105794124") is True
            and falsifier.get("verdict") == "SOUND_COUNTER_ROW_PRESENT"
            and falsifier.get("falsification_proven") is False
            and falsifier.get("product_mount_head")
            == "8b5b08dddeda482961ecfd432a5b5b40675b92ab"
            and not (REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier"
                     / f"{RUN_ID}.json").exists()),
        "accepted_bundle_pin_present": (
            bundle_path.is_file()
            and bundle_sha == "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"),
        "bundle_span_provenance": (
            span.get("applied") is True and span.get("n_candidates") == 1
            and span.get("n_selected") == 0 and span.get("n_abstained") == 1
            and span.get("abstained_ids") == ["gr_gerichte_ERZ 2010 25"]
            and span.get("abstention_reasons") == {"pivot_absent": 1}),
        "erz_incumbent_still_verified": (
            bool(erz) and erz.get("counter_evidence_verified") is True
            and erz.get("counter_status") == "candidate-limiting"
            and erz.get("counter_uncertainty") == 0.2
            and erz_text.startswith("Kantonsgericht von Graubünden\n"
                                    "Dretgira chantunala dal Grischun\n"
                                    "Tribunale cantonale dei Grigioni")),
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "pins": {"expected": {k: v[0] for k, v in PINS.items()},
                 "actual": {k: sha(REPO / v[1]) for k, v in PINS.items()},
                 "match": pin_checks},
        "prior_verification": {
            "path": P_VERIF_REL, "sha256": sha(REPO / P_VERIF_REL),
            "verdict": ver.get("verdict"), "core_ok": vchecks.get("core_ok"),
            "n_checks": len(vchecks),
            "n_checks_true": sum(1 for x in vchecks.values() if x is True),
        },
        "report": {"path": P_REPORT_REL, "sha256": sha(REPO / P_REPORT_REL),
                   "required_phrases_missing": report_missing},
        "correction_note": {"path": CORRECTION_NOTE_REL,
                            "sha256": sha(REPO / CORRECTION_NOTE_REL),
                            "required_phrases_missing": note_missing},
        "bundle": {
            "path": str(bundle_path), "sha256": bundle_sha,
            "applied": span.get("applied"), "n_candidates": span.get("n_candidates"),
            "n_selected": span.get("n_selected"), "n_abstained": span.get("n_abstained"),
            "abstained_ids": span.get("abstained_ids"),
            "abstention_reasons": span.get("abstention_reasons"),
            "erz_verified": erz.get("counter_evidence_verified"),
            "erz_status": erz.get("counter_status"),
            "erz_evidence_head": "\n".join(erz_text.splitlines()[:3]),
        },
        "falsifier_preserved": {
            "path": FALSIFIER_REL, "sha256": sha(REPO / FALSIFIER_REL),
            "verdict": falsifier.get("verdict"),
            "falsification_proven": falsifier.get("falsification_proven"),
            "measurement_disclosure": "4/5 enriched bundles defective; measurement unchanged; no bar moved; not re-run",
        },
    }


def h3_preserved_artifacts() -> dict:
    missing = [rel for rel in PRESERVED_PATHS if not (REPO / rel).is_file()]
    diff_snapshot = git("diff", "--name-only", SNAPSHOT_HEAD, "--", *PRESERVED_PATHS)
    diff_worktree = git("diff", "--name-only", "--", *PRESERVED_PATHS)
    frozen_pins = {
        "evaluation/frozen_bars/RULES_LABEL.json":
            "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
        "evaluation/frozen_bars/RULES_GEOMETRY.json":
            "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json":
            "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    }
    frozen_match = {rel: sha(REPO / rel) == exp for rel, exp in frozen_pins.items()}
    prior_checks = {}
    for rel in (PRIOR_501892_VERIF_REL, PRIOR_501892_REPORT_REL):
        ok_git = git("show", f"{SNAPSHOT_HEAD}:{rel}") is not None
        prior_checks[rel] = {"present_in_snapshot": ok_git,
                             "sha256": sha(REPO / rel)}
    checks = {
        "all_preserved_paths_present": missing == [],
        "no_preserved_path_modified_vs_snapshot": (diff_snapshot or "") == "",
        "no_preserved_path_modified_in_worktree": (diff_worktree or "") == "",
        "frozen_bars_unchanged": all(frozen_match.values()),
        "prior_501892_artifacts_present": all(
            x["present_in_snapshot"] for x in prior_checks.values()),
        "no_falsifier_rerun_artifact": not (
            REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier"
            / f"{RUN_ID}.json").exists(),
        "no_174k_rerun_artifact": not (
            REPO / "results/evaluation" / f"universal_174k_{RUN_ID}.json").exists(),
    }
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "preserved_paths_checked": PRESERVED_PATHS,
        "missing": missing,
        "diff_vs_snapshot_head": diff_snapshot or "",
        "diff_worktree": diff_worktree or "",
        "frozen_bars": frozen_match,
        "prior_501892_artifacts": prior_checks,
    }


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
    members_ok = True
    for rel, expected in hyp488["frozen_family_FROZEN"]["members_sha256_FROZEN"].items():
        if G.sha256_file(MOUNT / rel) != expected:
            members_ok = False
    inventory = G.post_repair_inventory()
    post_roles: dict[str, int] = {}
    for row in inventory:
        post_roles[row["role"]] = post_roles.get(row["role"], 0) + 1
    relation = G.multiset_relation(frozen_roles, post_roles)
    leg = G.leg_markers(hyp488)
    packet = G.packet_leg(hyp488)
    lang = G.language_ledger(family)
    product_state = load_json(MOUNT / "state/product.json")
    preconditions = {
        "P1_rejection_incumbent_leg_landed": leg["landed"],
        "P2_full_flagship_family_regenerated": relation["superset"],
        "P3_packet_of_record_non_vacuous": packet["non_vacuous"],
    }
    mount_head = G.git_head(MOUNT)
    agrees = (preconditions == prior_h4_recorded.get("preconditions")
              and (prior_h4_recorded.get("mount_head") is None
                   or mount_head == prior_h4_recorded.get("mount_head")))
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
        "item2_disposition": "EXECUTE_ITEM2" if all(preconditions.values())
        else "NOT_YET_DISCRIMINATING",
        "agrees_with_prior_pack": agrees,
    }


def _api(name: str) -> dict | list | None:
    p = REPO / API_DIR_REL / name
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
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    try:
        return (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds()
    except Exception:
        return None


def _http_status(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    if not p.is_file():
        return None
    first = p.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
    if not first:
        return None
    toks = first[0].split()
    return toks[-1] if toks else None


def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {name: sha(REPO / API_DIR_REL / name) == meta.get("sha256")
                  for name, meta in (manifest.get("files") or {}).items()}
    run = _api(f"run_{RESUMED}.json") or {}
    jobs = _api(f"jobs_{RESUMED}.json") or {}
    team, audit = _job(jobs, "team"), _job(jobs, "audit")
    checkrun_team = _api("checkrun_team_154806661590.json") or {}
    checkrun_audit = _api("checkrun_audit_154812747423.json") or {}
    team_ann = _api("annotations_team_154806661590.json") or []
    audit_ann = _api("annotations_audit_154812747423.json") or []
    audit_step = _step(audit, "Independent audit")
    audit_duration = _duration_s(audit_step.get("started_at"), audit_step.get("completed_at"))
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "manifest_has_14_pinned_captures": len(manifest.get("files") or {}) == 14,
        "run_concluded_failure": run.get("conclusion") == "failure",
        "run_head_sha_recorded":
            run.get("head_sha") == "53af703a0a760bcecbd64e5aebba2220db12f7ad",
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
        "team_checkrun_zero_annotations":
            (checkrun_team.get("output") or {}).get("annotations_count") == 0
            and checkrun_team.get("conclusion") == "success" and team_ann == [],
        "audit_job_failed": audit.get("conclusion") == "failure",
        "audit_failed_only_at_independent_audit":
            _step_names(audit, "failure") == ["Independent audit"],
        "audit_independent_step_duration_16s": audit_duration == 16.0,
        "audit_scope_and_gate_skipped":
            _step(audit, "Enforce audit scope and read gate").get("conclusion") == "skipped",
        "audit_persist_skipped":
            _step(audit, "Persist audit snapshot").get("conclusion") == "skipped",
        "integrate_skipped": _job(jobs, "integrate").get("conclusion") == "skipped",
        "resilience_succeeded": _job(jobs, "resilience").get("conclusion") == "success",
        "audit_single_exit_1_annotation_line_39":
            len(audit_ann) == 1
            and audit_ann[0].get("message") == AUDIT_STEP_EXIT_1
            and audit_ann[0].get("annotation_level") == "failure"
            and audit_ann[0].get("path") == ".github"
            and audit_ann[0].get("start_line") == 39,
        "audit_checkrun_captured_one_annotation":
            (checkrun_audit.get("output") or {}).get("annotations_count") == 1
            and checkrun_audit.get("conclusion") == "failure",
        "job_logs_http_403_both":
            _http_status("job_logs_50196463343_audit_http_headers.txt") == "403"
            and _http_status("job_logs_50196463343_team_http_headers.txt") == "403",
        "snapshot_has_no_audit_ref_in_h1": h1["origin_audit_ref_local"] is None
            and h1["remote_audit_ref_present_in_capture"] is False,
        "lab_evaluation_unmoved_in_h1":
            h1["origin_lab_evaluation_ref"] == PREDECESSOR_HEAD,
        "current_run_capture_in_progress":
            (_api("run_50198420080_inprogress.json") or {}).get("id") == 50198420080,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "evidence_file_pins": pin_checks,
        "run": {k: run.get(k) for k in ("id", "conclusion", "status", "head_sha")},
        "jobs": {n: {"id": _job(jobs, n).get("id"),
                     "conclusion": _job(jobs, n).get("conclusion"),
                     "failed_steps": _step_names(_job(jobs, n), "failure"),
                     "skipped_steps": _step_names(_job(jobs, n), "skipped")}
                 for n in ("team", "audit", "resilience", "integrate")},
        "audit_failed_step": {
            "name": audit_step.get("name"),
            "started_at": audit_step.get("started_at"),
            "completed_at": audit_step.get("completed_at"),
            "duration_s": audit_duration,
        },
        "audit_annotations": audit_ann,
        "job_logs_http_status": {
            "audit": _http_status("job_logs_50196463343_audit_http_headers.txt"),
            "team": _http_status("job_logs_50196463343_team_http_headers.txt"),
        },
        "statement": (
            "Run 50196463343's TEAM job SUCCEEDED with all steps success, including "
            "'Run lane cycle', 'Validate active MVP producer state', 'Clean generated "
            "junk', 'Enforce lane write scope' and 'Persist team snapshot', and "
            "persisted commit 8f47ad5c. Its AUDIT job FAILED only at 'Independent "
            "audit' (16 s) with one failure annotation 'Process completed with exit "
            "code 1.' at .github line 39; gate-reader and persist-audit steps and "
            "integrate were skipped; resilience succeeded and dispatched this resume. "
            "No gate or audit ref exists, origin/lab/evaluation is unmoved at "
            "84ad0cee. Both job-log endpoints return HTTP 403 unauthenticated, so the "
            "exact production audit error is NOT asserted. Same mode-C audit-leg "
            "signature as the prior chain; NOT a verdict on snapshot content."
        ),
    }


def controls(hyp: dict, h1: dict, h2: dict, h3: dict, freeze: dict) -> dict:
    hyp_sha = sha(REPO / HYP_REL)
    freeze_hyp_sha = (freeze.get("hypothesis") or {}).get("sha256") \
        if isinstance(freeze.get("hypothesis"), dict) else freeze.get("hypothesis_sha256")
    c = {}
    c["C1_freeze_pins_match"] = {
        "holds": bool(
            hyp_sha is not None
            and freeze_hyp_sha == hyp_sha
            and ((freeze.get("instrument") or {}).get("sha256") == sha(REPO / INSTRUMENT_REL))
            and ((freeze.get("test") or {}).get("sha256") == sha(REPO / TEST_REL))),
        "detail": {"hypothesis_sha256": hyp_sha,
                   "frozen_hypothesis_sha256": freeze_hyp_sha,
                   "instrument_sha256": sha(REPO / INSTRUMENT_REL),
                   "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
                   "test_sha256": sha(REPO / TEST_REL),
                   "frozen_test_sha256": (freeze.get("test") or {}).get("sha256")},
    }
    c["C2_frozen_bars_unchanged"] = {
        "holds": all((h3.get("frozen_bars") or {}).values()) and bool(h3.get("frozen_bars")),
        "detail": h3.get("frozen_bars"),
    }
    c["C3_snapshot_artifacts_unmodified"] = {
        "holds": (h3.get("checks") or {}).get("no_preserved_path_modified_vs_snapshot") is True
        and (h3.get("checks") or {}).get("no_preserved_path_modified_in_worktree") is True,
        "detail": {"diff_vs_snapshot_head": h3.get("diff_vs_snapshot_head"),
                   "diff_worktree": h3.get("diff_worktree")},
    }
    c["C4_no_rerun_of_closed_work"] = {
        "holds": (h3.get("checks") or {}).get("no_falsifier_rerun_artifact") is True
        and (h3.get("checks") or {}).get("no_174k_rerun_artifact") is True
        and (h2.get("checks") or {}).get("falsifier_preserved_not_rerun") is True,
        "detail": {"falsifier_rerun": False, "universal_174k_rerun": False},
    }
    c["C5_snapshot_state_defects_bounded"] = {
        "holds": (h1.get("checks") or {}).get("snapshot_state_refcount_mismatch_recorded") is True
        and (h1.get("checks") or {}).get("snapshot_state_run_stamp_not_advanced_recorded") is True,
        "detail": h1.get("snapshot_state_defects"),
    }
    return c


def post_update_state_check() -> dict:
    files = ("state/evaluation.json", "evaluation/state/evaluation.json")
    data = {}
    checks = {}
    for rel in files:
        p = REPO / rel
        d = load_json(p) if p.is_file() else {}
        data[rel] = d
        refs = d.get("evidence_refs") or []
        missing = [r for r in refs if not (REPO / r).is_file()]
        checks[f"{rel}:refs_resolve"] = missing == []
        checks[f"{rel}:refs_n_matches"] = d.get("evidence_refs_n") == len(refs)
        checks[f"{rel}:refs_unique"] = len(refs) == len(set(refs))
        checks[f"{rel}:direction_68"] = d.get("direction_version") == 68
        checks[f"{rel}:cycle_not_initialized"] = d.get("cycle_status") != "INITIALIZED"
        checks[f"{rel}:cycle_complete"] = d.get("cycle_status") == "COMPLETE"
        checks[f"{rel}:accepted_unchanged"] = d.get("accepted_run_id") == 40258497460
        checks[f"{rel}:run_ids_advanced"] = (
            d.get("proposed_run_id") == 50198420080 and d.get("github_run") == 50198420080
            and d.get("resumed_run_id") == 50196463343
            and d.get("operational_resume_of") == 50196463343)
        checks[f"{rel}:posture_false"] = all(d.get(k) is False for k in (
            "continue_recommended", "packet_admitted", "machine_gate_ready",
            "human_gate_ready", "owner_decision_required", "ready_for_owner_session"))
        checks[f"{rel}:audit_pending"] = d.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
        checks[f"{rel}:block_present"] = isinstance(
            d.get("operational_resume_50198420080"), dict)
        checks[f"{rel}:prior_688_refs_preserved"] = len(refs) >= 688
    checks["both_state_files_identical"] = (
        data[files[0]] == data[files[1]])
    try:
        r = subprocess.run([sys.executable, "-m", "evaluation.state_integrity_gate"],
                           cwd=str(REPO), capture_output=True, text=True, timeout=120)
        gate = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        gate_rc = r.returncode
    except Exception as e:
        gate, gate_rc = {"error": str(e)}, 99
    checks["state_integrity_gate_exit_0"] = gate_rc == 0 and gate.get("exit_code") == 0
    return {
        "checks": checks,
        "all_pass": all(checks.values()),
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "state_integrity_gate": gate,
        "state_integrity_gate_returncode": gate_rc,
        "n_refs": {rel: len((data[rel].get("evidence_refs") or [])) for rel in files},
        "n_refs_recorded": {rel: data[rel].get("evidence_refs_n") for rel in files},
    }


def run(out_path: Path, post_update: bool = False) -> int:
    started = time.time()
    hyp = load_json(REPO / HYP_REL)
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    hyp488 = load_json(REPO / HYP488_REL)
    prior_verif = load_json(REPO / P_VERIF_REL) if (REPO / P_VERIF_REL).is_file() else {}

    h1 = h1_snapshot_facts()
    h2 = h2_prior_deliverable()
    h3 = h3_preserved_artifacts()
    prior_h4 = {
        "preconditions": {
            "P1_rejection_incumbent_leg_landed": True,
            "P2_full_flagship_family_regenerated": False,
            "P3_packet_of_record_non_vacuous": False,
        },
        "mount_head": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
        if ((prior_verif.get("checks") or {}).get("core_ok") is True)
        else None,
    }
    h4 = h4_precondition_now(hyp488, prior_h4)
    o5 = o5_orchestration_evidence(h1)
    ctrls = controls(hyp, h1, h2, h3, freeze)
    failed_controls = [k for k, v in ctrls.items() if v.get("holds") is not True]
    core_fail = failed_controls or not (h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    verdict = "INTEGRITY_FAILURE" if core_fail else VERDICT_PASS
    post = post_update_state_check() if post_update else None
    if post_update and not post["all_pass"]:
        verdict = "INTEGRITY_FAILURE"

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "post_update_recheck": post_update,
        "generated_at_utc": utc_now(),
        "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict,
        "exit_code": 0 if verdict == VERDICT_PASS else 2,
        "snapshot_head": SNAPSHOT_HEAD,
        "hypothesis": {"path": HYP_REL, "sha256": sha(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha(REPO / FREEZE_REL)},
        "instrument": {"path": INSTRUMENT_REL, "sha256": sha(REPO / INSTRUMENT_REL)},
        "test": {"path": TEST_REL, "sha256": sha(REPO / TEST_REL)},
        "H1_snapshot_git_facts": h1,
        "H2_prior_verification_and_correction_deliverable": h2,
        "H3_preserved_artifacts": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "controls": ctrls,
        "failed_controls": failed_controls,
        "post_update_state_check": post,
        "v68_item1_deliverable_verified": bool(
            (h2.get("checks") or {}).get("correction_note_required_phrases") is True
            and (h2.get("checks") or {}).get("accepted_bundle_pin_present") is True),
        "item2_status": h4.get("item2_disposition"),
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls": 0,
        "frozen_bar_moved": False,
        "frozen_edit": False,
        "serve_verdict_issued": False,
        "numeric_environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "owner_decision_required": False,
            "ready_for_owner_session": False,
        },
        "claim_ceiling": (
            "Operational resume and verification of the persisted 50196463343 snapshot "
            "and the v68 item-(1) report-only correction of record. No new quality "
            "measurement, no admission/serve verdict, no human-gate claim, no bar "
            "movement, no falsifier or 174k rerun; item-(2) remains "
            "NOT_YET_DISCRIMINATING. The audit-leg failure diagnosis is bounded because "
            "production job logs are HTTP 403 unauthenticated."
        ),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict,
        "exit_code": record["exit_code"],
        "H1": h1["all_pass"],
        "H2": h2["all_pass"],
        "H3": h3["all_pass"],
        "failed_controls": failed_controls,
        "O5": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "item2_status": record["item2_status"],
        "post_update": post["all_pass"] if post else None,
        "out": str(out_path),
    }, indent=1))
    return record["exit_code"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-update", action="store_true")
    args = ap.parse_args(argv)
    return run(Path(args.out), post_update=args.post_update)


if __name__ == "__main__":
    raise SystemExit(main())
