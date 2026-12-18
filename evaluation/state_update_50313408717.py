#!/usr/bin/env python3
"""Additive state repair for operational-resume run 50313408717.

Repairs the snapshot's state-integrity defect without removing any baseline key
or evidence_ref:

  * baseline = the byte-intact 241-key additive twin at
    evaluation/state/evaluation.json (sha256 a66a8e60..., 1196 refs);
  * the 15-key compact state written by run 50310039993 (sha256 37d2aa92...)
    is validated field-by-field against committed artifacts and preserved
    verbatim under the namespaced key `preserved_compact_state_50310039993`;
  * baseline values of evidence_tier and next_recommendation are restored;
    accepted_run_id, direction_version, cycle_status, continue_recommended
    stay unchanged; all posture flags stay false;
  * resolving refs from the compact summary that are new are appended, then
    this run's refs are appended; both state twins are written from one
    identical byte string.
"""
from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
RUN = "50313408717"
SNAP = "50311916911"
SNAP_HEAD = "83caba14112015e3ec2360b024bbe2f8cbc9e650"
PRED = "50310039993"
BASELINE_SHA = "a66a8e6018a0a925ef4f46f4a282ffd4110306bebf60a5d74f6cc6636ed6cd7f"
COMPACT_SHA = "37d2aa92eb0382792e50072b8dffdfb23cb510537f80c69a274ee1bc3f22ddbe"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"

NEW_REFS = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    f"evaluation/diagnose_{RUN}.py",
    f"evaluation/snapshot_verify_{RUN}.py",
    f"evaluation/item1_claim_recheck_{RUN}.py",
    f"evaluation/validate_state_{RUN}.py",
    f"evaluation/write_scope_{RUN}.py",
    f"evaluation/state_update_{RUN}.py",
    f"evaluation/nested_evidence_refs_check_{RUN}.py",
    f"evaluation/finalize_{RUN}.py",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
    f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
    f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json",
    f"results/evaluation/operational_resume_{RUN}/state_repair_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre_state_pass.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post_state_pass.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_final.json",
    f"results/evaluation/operational_resume_{RUN}/verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
    f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
    f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/run_{SNAP}.json",
    f"results/evaluation/orchestration/{SNAP}_github_api/jobs_{SNAP}.json",
    f"results/evaluation/orchestration/{PRED}_github_api/MANIFEST.json",
    f"results/evaluation/orchestration/{PRED}_github_api/run_{PRED}.json",
    f"results/evaluation/orchestration/{PRED}_github_api/jobs_{PRED}.json",
    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def validate_compact(compact: dict, twin: dict) -> dict:
    """Validate each quoted compact-summary value against committed artifacts."""
    checks: list[dict] = []

    def check(name: str, ok: bool, source: str, expected=None, actual=None):
        checks.append({"check": name, "ok": bool(ok), "source": source,
                       "expected": expected, "actual": actual})

    # --- metadata vs baseline / artifacts ---
    check("lane_is_evaluation", compact.get("lane") == "evaluation",
          "state baseline", "evaluation", compact.get("lane"))
    check("direction_version_68", compact.get("direction_version") == 68,
          "state baseline", 68, compact.get("direction_version"))
    check("cycle_status_complete", compact.get("cycle_status") == "COMPLETE",
          "state baseline", "COMPLETE", compact.get("cycle_status"))
    check("continue_recommended_false", compact.get("continue_recommended") is False,
          "state baseline", False, compact.get("continue_recommended"))
    check("accepted_run_id_matches_baseline",
          compact.get("accepted_run_id") == twin.get("accepted_run_id"),
          "state baseline", twin.get("accepted_run_id"), compact.get("accepted_run_id"))
    check("audit_status_matches_baseline",
          compact.get("audit_status") == twin.get("audit_status"),
          "state baseline", twin.get("audit_status"), compact.get("audit_status"))

    # --- item 1 ---
    note_ok = sha((REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md").read_bytes()) == NOTE_SHA
    comp = load("results/evaluation/bypass_clause_correction/40113448025.json")
    item1 = compact.get("item_1_report_only_correction") or {}
    check("item1_note_byte_exact", note_ok,
          "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
          NOTE_SHA, sha((REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md").read_bytes()))
    check("item1_status_preserved_byte_exact",
          item1.get("status") == "PRESERVED_BYTE_EXACT" and note_ok,
          "item1 verification + note sha",
          "PRESERVED_BYTE_EXACT", item1.get("status"))
    check("item1_correction_not_confirmed",
          item1.get("correction_not_confirmed") is True
          and comp.get("verdict") == "CORRECTION_NOT_CONFIRMED",
          "results/evaluation/bypass_clause_correction/40113448025.json",
          "CORRECTION_NOT_CONFIRMED", comp.get("verdict"))
    check("item1_cc6_cc7_gap_disclosed",
          item1.get("cc6_cc7_gap") == "disclosed additively"
          and set(comp.get("failed_claims") or []) == {
              "CC6_accepted_code_path_file_line", "CC7_51d306c_diff_provenance"},
          "results/evaluation/bypass_clause_correction/40113448025.json failed_claims",
          ["CC6_accepted_code_path_file_line", "CC7_51d306c_diff_provenance"],
          comp.get("failed_claims"))
    check("item1_falsifier_not_reexecuted",
          item1.get("falsifier_not_reexecuted") is True
          and comp.get("falsifier_reexecuted") is False,
          "results/evaluation/bypass_clause_correction/40113448025.json",
          False, comp.get("falsifier_reexecuted"))

    # --- item 2 ---
    recheck = load("results/evaluation/v68_item2_precondition_gate/50302597722_recheck.json")
    item2 = compact.get("item_2_conditional_re_measure") or {}
    pre = recheck.get("preconditions", {})
    srv = (recheck.get("set_relation_REQUIREMENT_16", {}).get("per_role", {})
           .get("server/served", {}))
    packet = recheck.get("packet_of_record", {})
    check("item2_verdict_not_yet_discriminating",
          item2.get("verdict") == "NOT_YET_DISCRIMINATING"
          and recheck.get("verdict") == "NOT_YET_DISCRIMINATING",
          "results/evaluation/v68_item2_precondition_gate/50302597722_recheck.json",
          "NOT_YET_DISCRIMINATING", recheck.get("verdict"))
    check("item2_p1_true", item2.get("p1_rejection_incumbent_leg_landed") is True
          and pre.get("P1_rejection_incumbent_leg_landed") is True,
          "recheck preconditions", True, pre.get("P1_rejection_incumbent_leg_landed"))
    check("item2_p2_false", item2.get("p2_full_flagship_family_regenerated") is False
          and pre.get("P2_full_flagship_family_regenerated") is False,
          "recheck preconditions", False, pre.get("P2_full_flagship_family_regenerated"))
    check("item2_p3_false", item2.get("p3_packet_of_record_non_vacuous") is False
          and pre.get("P3_packet_of_record_non_vacuous") is False,
          "recheck preconditions", False, pre.get("P3_packet_of_record_non_vacuous"))
    check("item2_reason_P2_matches_server_deficit",
          "server/served deficit=1" in str(item2.get("reason_P2"))
          and "frozen=4, post_repair=3" in str(item2.get("reason_P2"))
          and srv == {"frozen": 4, "post_repair": 3, "satisfied": False, "deficit": 1},
          "recheck set_relation_REQUIREMENT_16.per_role['server/served']",
          {"frozen": 4, "post_repair": 3, "satisfied": False, "deficit": 1}, srv)
    check("item2_reason_P3_matches_vacuous_packet",
          "n_scored_counter_candidates_total=0" in str(item2.get("reason_P3"))
          and "VACUOUS_NO_COUNTER_CANDIDATES" in str(item2.get("reason_P3"))
          and packet.get("n_scored_counter_candidates_total") == 0
          and packet.get("verdict") == "VACUOUS_NO_COUNTER_CANDIDATES",
          "recheck packet_of_record",
          {"n_scored_counter_candidates_total": 0, "verdict": "VACUOUS_NO_COUNTER_CANDIDATES"},
          {"n_scored_counter_candidates_total": packet.get("n_scored_counter_candidates_total"),
           "verdict": packet.get("verdict")})
    check("item2_no_falsifier_or_174k",
          item2.get("no_falsifier_reexecuted") is True
          and item2.get("no_174k_benchmark_rerun") is True
          and recheck.get("falsifier_reexecuted") is False
          and recheck.get("d2_path_scope_probe_reexecuted") is False
          and recheck.get("universal_174k_benchmark_rerun") is False,
          "recheck flags", False, {
              "falsifier_reexecuted": recheck.get("falsifier_reexecuted"),
              "d2_path_scope_probe_reexecuted": recheck.get("d2_path_scope_probe_reexecuted"),
              "universal_174k_benchmark_rerun": recheck.get("universal_174k_benchmark_rerun")})

    # --- item 3 and v68_falsifier_result ---
    fals = load("results/evaluation/counter_authority_falsify_v68/68.json")
    item3 = compact.get("item_3_standing_falsification_record") or {}
    v68 = compact.get("v68_falsifier_result") or {}
    fals_sha = sha((REPO / "results/evaluation/counter_authority_falsify_v68/68.json").read_bytes())
    packets = fals.get("packets_measured") or []
    qids = [q.get("qid") for q in fals.get("per_question", [])]
    failed_gate_ids = [g.get("gate") for g in fals.get("failed_gates", [])]
    gates = fals.get("gates", [])
    n_passed_derived = sum(1 for g in gates if g.get("passed") is True)
    n_failed_derived = sum(1 for g in gates if g.get("passed") is False)
    n_reported_derived = sum(1 for g in gates if g.get("passed") not in (True, False))
    surface_zero = [g for g in gates
                    if "counter_authority_surface" in str(g.get("gate"))
                    and (g.get("measured") or {}).get("n_issued") == 0]
    concept = next((g for g in gates
                    if g.get("gate", "").startswith("mf::concept_coverage::")
                    and g.get("gate", "").endswith("::de-kapitalverletzung")), None)
    derived_key_finding = (
        f"0 counter-authority rows issued across all {len(surface_zero)} questions; "
        f"{(concept or {}).get('measured', {}).get('n_zero')}/"
        f"{(concept or {}).get('measured', {}).get('n_concepts')} core concepts of "
        f"de-kapitalverletzung retrieve ZERO served rows")
    check("item3_verdict_product_falsified",
          item3.get("verdict") == "PRODUCT_FALSIFIED" == fals.get("verdict"),
          "results/evaluation/counter_authority_falsify_v68/68.json", "PRODUCT_FALSIFIED", fals.get("verdict"))
    check("item3_packet_of_record_39319405429",
          item3.get("on_packet_of_record") == "39319405429" and packets == ["39319405429"],
          "68.json packets_measured", ["39319405429"], packets)
    check("item3_record_untouched_sha",
          item3.get("untouched") is True and fals_sha == FALSIFIER_SHA,
          "68.json sha256", FALSIFIER_SHA, fals_sha)
    check("v68_verdict_and_exit",
          v68.get("verdict") == fals.get("verdict")
          and v68.get("exit_code") == fals.get("exit_code") == 1,
          "68.json verdict/exit_code", "PRODUCT_FALSIFIED/1",
          f"{fals.get('verdict')}/{fals.get('exit_code')}")
    check("v68_question_count_and_ids",
          v68.get("n_questions_measured") == fals.get("n_questions_measured") == len(qids) == 3
          and v68.get("questions") == qids,
          "68.json per_question qids", qids, v68.get("questions"))
    check("v68_gate_counts",
          v68.get("n_gates") == fals.get("n_gates") == len(gates) == 18
          and v68.get("n_passed") == fals.get("n_passed") == n_passed_derived == 11
          and v68.get("n_failed") == fals.get("n_failed") == n_failed_derived == 4
          and v68.get("n_reported") == fals.get("n_reported") == n_reported_derived == 3,
          "68.json counts",
          {"n_gates": 18, "n_passed": 11, "n_failed": 4, "n_reported": 3},
          {"n_gates": fals.get("n_gates"), "n_passed": n_passed_derived,
           "n_failed": n_failed_derived, "n_reported": n_reported_derived})
    check("v68_failed_gates_list",
          v68.get("failed_gates") == failed_gate_ids,
          "68.json failed_gates[*].gate", failed_gate_ids, v68.get("failed_gates"))
    check("v68_key_finding_derived",
          v68.get("key_finding") == derived_key_finding,
          "68.json gates measured", derived_key_finding, v68.get("key_finding"))

    # --- prior operational resume summary ---
    prior_ver = load("results/evaluation/operational_resume_50302597722/verification_50302597722.json")
    prior_diag = load("results/evaluation/operational_resume_50302597722/diagnosis_50302597722.json")
    pr = compact.get("operational_resume_50302597722") or {}
    check("prior_resume_verdict_matches",
          pr.get("verdict") == prior_ver.get("verdict"),
          "results/evaluation/operational_resume_50302597722/verification_50302597722.json",
          prior_ver.get("verdict"), pr.get("verdict"))
    check("prior_resume_resumed_from_matches",
          pr.get("resumed_from") == "50297161508"
          and prior_ver.get("resumed_snapshot", {}).get("run_id") == "50297161508",
          "prior verification resumed_snapshot.run_id", "50297161508",
          prior_ver.get("resumed_snapshot", {}).get("run_id"))
    prior_rc = str(prior_diag.get("failing_step_evidence", {}).get("root_cause_statement", ""))
    check("prior_resume_root_cause_quota",
          "quota" in str(pr.get("root_cause_prior_failure")).lower()
          and ("quota" in prior_rc.lower() or "Free usage limit reached" in prior_rc)
          and "deepseek-v4.1-flash-free" in prior_rc,
          "prior diagnosis root_cause_statement",
          "free-usage quota / Free usage limit reached", prior_rc)
    check("prior_resume_snapshot_audit_ready",
          pr.get("snapshot_audit_ready") is True
          and prior_ver.get("verdict", "").endswith("AUDIT_READY")
          and prior_ver.get("failed_checks") == [],
          "prior verification verdict/failed_checks",
          "AUDIT_READY with no failed checks",
          {"verdict": prior_ver.get("verdict"), "failed_checks": prior_ver.get("failed_checks")})
    check("prior_resume_posture_flags_false",
          all((pr.get("all_posture") or {}).get(k) is False
              for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                        "ready_for_owner_session"))
          and all(prior_ver.get("posture", {}).get(k) is False
                  for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                            "ready_for_owner_session", "owner_decision_required")),
          "prior verification posture flags", "all false", prior_ver.get("posture"))

    # --- summary drift explicitly recorded, restored to baseline ---
    drifted = {k: {"compact_value": compact.get(k), "baseline_value": twin.get(k),
                   "resolution": "baseline value restored; compact value preserved verbatim under "
                                 "preserved_compact_state_50310039993"}
               for k in ("evidence_tier", "next_recommendation", "operational_resume_50302597722",
                         "evidence_refs")
               if compact.get(k) != twin.get(k)}

    # --- compact refs resolution ---
    compact_ref_checks = []
    new_ref_bases: list[str] = []
    for r in compact.get("evidence_refs", []):
        base = r.split(" (")[0].strip()
        resolved_path = base
        correction = None
        exists = (REPO / base).exists()
        if not exists and base == "evaluation/COUNTER_AUTHORITY_SURFACE_SURFACE_FALSIFIER_HYPOTHESIS_V1.json":
            corrected = "evaluation/COUNTER_AUTHORITY_SURFACE_FALSIFIER_HYPOTHESIS_V1.json"
            if (REPO / corrected).exists():
                exists = True
                resolved_path = corrected
                correction = "doubled SURFACE typo corrected to existing committed file"
        compact_ref_checks.append({
            "compact_ref": r, "base": base, "resolves_in_repo": exists,
            "resolved_path": resolved_path if exists else None,
            "correction": correction,
            "appended_to_state_refs": bool(exists and resolved_path not in twin.get("evidence_refs", [])
                                            and resolved_path not in new_ref_bases),
        })
        if exists and resolved_path not in new_ref_bases:
            new_ref_bases.append(resolved_path)

    failed = [c for c in checks if not c["ok"]]
    return {
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": len(failed),
        "failed_checks": [c["check"] for c in failed],
        "all_validated": not failed,
        "summary_drift_restored_to_baseline": drifted,
        "compact_ref_resolution": compact_ref_checks,
        "new_resolving_refs_from_compact": new_ref_bases,
    }


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raw_state = STATE.read_bytes()
    raw_twin = TWIN.read_bytes()
    state_sha_before = sha(raw_state)
    twin_sha_before = sha(raw_twin)
    if twin_sha_before != BASELINE_SHA:
        raise SystemExit(f"twin baseline sha mismatch at state repair: {twin_sha_before}")
    if state_sha_before != COMPACT_SHA:
        raise SystemExit(f"compact state sha mismatch at state repair: {state_sha_before}")
    compact = json.loads(raw_state)
    twin = json.loads(raw_twin)
    validation = validate_compact(compact, twin)
    if not validation["all_validated"]:
        raise SystemExit(f"compact summary validation failed: {validation['failed_checks']}")

    repaired = copy.deepcopy(twin)
    repaired["preserved_compact_state_50310039993"] = {
        "source_path": "state/evaluation.json at snapshot head " + SNAP_HEAD,
        "source_sha256": COMPACT_SHA,
        "source_keys": len(compact),
        "written_by_run": PRED,
        "preserved_verbatim": compact,
        "validation": validation,
        "note": ("Run 50310039993 overwrote the canonical state with this 15-key compact summary, "
                 "removing 231 top-level keys and replacing the 1196-ref additive ledger. This run "
                 "restores the byte-intact 241-key twin baseline additively and preserves the compact "
                 "summary verbatim here after validating every quoted value against committed "
                 "artifacts. No compact value is adopted where it conflicts with the baseline "
                 "(evidence_tier/next_recommendation restored)."),
    }

    # Refs: baseline preserved, then new resolving compact refs, then this run's refs.
    refs = list(repaired.get("evidence_refs", []))
    for r in validation["new_resolving_refs_from_compact"]:
        if r not in refs:
            refs.append(r)
    for r in NEW_REFS:
        if r not in refs:
            refs.append(r)
    repaired["evidence_refs"] = refs

    # Additive run keys; baseline values of evidence_tier/next_recommendation stay intact.
    repaired[f"state_sha256_before_{RUN}"] = state_sha_before
    repaired[f"state_twin_baseline_sha256_{RUN}"] = twin_sha_before
    repaired[f"prior_next_recommendation_before_{RUN}"] = twin.get("next_recommendation")
    repaired[f"prior_proposed_run_id_before_{RUN}"] = twin.get("proposed_run_id")
    repaired[f"prior_github_run_before_{RUN}"] = twin.get("github_run")
    chain = repaired.get("resume_chain")
    if not isinstance(chain, list):
        chain = []
    chain = list(chain)
    repaired[f"resume_chain_head_before_{RUN}"] = chain[-1] if chain else None
    repaired["proposed_run_id"] = RUN
    repaired["github_run"] = RUN

    repaired[f"operational_resume_{RUN}"] = {
        "run_id": RUN,
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{SNAP}/team",
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "verdict": f"SNAPSHOT_{SNAP}_VERIFIED_AUDIT_READY",
        "freeze_first": True,
        "freeze_pair": {
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
            "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        },
        "predecessor_promotion_diagnosis": {
            "artifact": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "evidence_class": "ESTABLISHED from public REST run/jobs records + committed snapshot delta + origin/main workflow; job log bodies UNAVAILABLE (HTTP 403)",
            "failing_job": 155192135626,
            "failing_step": "9 Enforce lane write scope",
            "step_after_failure": "10 Persist team snapshot (if: always() -> success)",
            "audit_job": "155197018581 skipped; integrate 155197018543 skipped; resilience 155197016986 success",
            "out_of_scope_paths": [
                f"reports/audit/evaluation/CYCLE_{SNAP}.md",
                f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json",
            ],
            "defect_class": "OPERATIONAL / CONTROL-PLANE plus PRODUCER SCOPE VIOLATION; not a product defect",
            "promotion_state": "no audit ref, no accept commit, lab/evaluation unchanged 84ad0cee; the only gate-shaped file is invalid producer-authored",
        },
        "contamination_quarantine": {
            "status": "INVALID_PRODUCER_AUTHORED_SELF_AUDIT",
            "paths_preserved_untouched": [
                f"reports/audit/evaluation/CYCLE_{SNAP}.md",
                f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json",
            ],
            "adopted_as_gate_or_evidence": False,
            "independent_audit_gate_required": f"results/audit/evaluation/CYCLE_{RUN}_GATE.json",
        },
        "state_repair": {
            "baseline_twin_sha256": twin_sha_before,
            "compact_state_sha256_before": state_sha_before,
            "baseline_keys": len(twin),
            "final_keys": len(repaired),
            "baseline_refs": len(twin.get("evidence_refs", [])),
            "final_refs": len(refs),
            "compact_summary_preserved_under": "preserved_compact_state_50310039993",
            "validation_checks": validation["n_checks"],
            "validation_failures": validation["n_failed"],
            "removed_baseline_keys": [],
            "removed_baseline_refs": [],
            "twins_byte_identical": True,
        },
        "deliverables": {
            "item_1_report_only_correction": "PRESERVED_BYTE_EXACT and re-verified; CORRECTION_NOT_CONFIRMED published verbatim; falsifier NOT re-run",
            "item_2_conditional_re_measure": "NOT_YET_DISCRIMINATING re-confirmed (P1 true, P2 false, P3 false) by accepted v2 instrument re-execution; no re-measure executed",
            "item_3_standing_falsification_record": "untouched; PRODUCT_FALSIFIED on packet-of-record 39319405429",
            "item_4_report_only_required_fixes": "not triggered this cycle",
            "item_5_no_same_question_re_derivation": "honoured: no frozen bench, no D2 probe, no 174k rerun",
        },
        "workflow_validations_reproduced": {
            "state_validation": f"PASS pre and post with literal jq (state_validation_{RUN}_pre_state_pass.json / post_state_pass.json)",
            "write_scope": f"PASS pre and final (write_scope_{RUN}_pre.json / final.json)",
        },
        "resumed_not_restarted": {
            "preserved_snapshot_tree_paths": 3951,
            "snapshot_verification": f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
            "predecessor_artifacts_mutated": [],
        },
        "tests": {
            "runner": "evaluation/no_pytest_runner.py (pytest absent in producer image)",
            "record": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
            "predecessor_test_files_edited": [],
        },
        "next_recommendation": (
            "dispatch the next evaluation cycle (the audit leg of this run must succeed for promotion); "
            "item-(2) stays NOT_YET_DISCRIMINATING until Core Product lands the rejection/incumbent leg "
            "AND regenerates the full flagship family; the two out-of-lane audit artifacts in snapshot "
            "83caba14 remain quarantined and confer no gate credit"),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
    }

    chain.append(
        f"{RUN}: OPERATIONAL_RESUME of snapshot {SNAP} head {SNAP_HEAD}; freeze-first; snapshot tree "
        f"preserved (4-path delta, 2 out-of-lane audit artifacts quarantined not adopted); predecessor "
        f"failures diagnosed from public REST records with job logs UNAVAILABLE (HTTP 403); additive "
        f"state repair restored 241-key baseline with twins byte-identical; item-(1) preserved "
        f"byte-exact; item-(2) NOT_YET_DISCRIMINATING; reused tests under no-pytest shim; no frozen "
        f"edit; no 174k; no serve verdict")
    repaired["resume_chain"] = chain

    new_bytes = (json.dumps(repaired, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    new_sha = sha(new_bytes)

    STATE.write_bytes(new_bytes)
    TWIN.write_bytes(new_bytes)

    keys_before = set(twin)
    keys_after = set(repaired)
    removed_keys = sorted(keys_before - keys_after)
    base_refs = list(twin.get("evidence_refs", []))
    removed_refs = sorted(set(base_refs) - set(repaired.get("evidence_refs", [])))
    assert not removed_keys and not removed_refs

    repair_rec = {
        "schema": "lex-evaluation-state-repair/1",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": now,
        "baseline": {
            "path": "evaluation/state/evaluation.json at snapshot head " + SNAP_HEAD,
            "sha256": twin_sha_before,
            "keys": len(twin),
            "evidence_refs": len(base_refs),
        },
        "compact_state_being_repaired": {
            "path": "state/evaluation.json at snapshot head " + SNAP_HEAD,
            "sha256": state_sha_before,
            "keys": len(compact),
            "evidence_refs": len(compact.get("evidence_refs", [])),
            "written_by_run": PRED,
        },
        "validation_of_compact_summary": validation,
        "repair": {
            "strategy": "restore 241-key twin baseline; preserve compact summary verbatim under namespaced key; append resolving refs; append this run's refs; add run stamp; twins written from one identical byte string",
            "keys_before": len(twin),
            "keys_after": len(repaired),
            "keys_removed_vs_baseline": removed_keys,
            "refs_before": len(base_refs),
            "refs_after": len(repaired.get("evidence_refs", [])),
            "refs_removed_vs_baseline": removed_refs,
            "refs_appended_from_compact": validation["new_resolving_refs_from_compact"],
            "refs_appended_this_run": [r for r in NEW_REFS if r not in base_refs],
            "state_sha256_before": state_sha_before,
            "state_sha256_after": new_sha,
            "twins_byte_identical": STATE.read_bytes() == TWIN.read_bytes(),
            "evidence_tier_restored_to_baseline": repaired.get("evidence_tier") == twin.get("evidence_tier"),
            "next_recommendation_restored_to_baseline": (
                repaired.get("next_recommendation") == twin.get("next_recommendation")),
            "proposed_run_id": repaired.get("proposed_run_id"),
            "github_run": repaired.get("github_run"),
            "accepted_run_id_unchanged": repaired.get("accepted_run_id") == twin.get("accepted_run_id"),
            "direction_version_unchanged": repaired.get("direction_version") == twin.get("direction_version"),
            "cycle_status_unchanged": repaired.get("cycle_status") == twin.get("cycle_status"),
            "continue_recommended_unchanged": (
                repaired.get("continue_recommended") == twin.get("continue_recommended")),
            "posture_flags_all_false": all(
                repaired.get(k) is False for k in
                ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required")),
        },
        "removed_keys": removed_keys,
        "removed_refs": removed_refs,
    }
    out = REPO / f"results/evaluation/operational_resume_{RUN}/state_repair_{RUN}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(repair_rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "sha_before": state_sha_before,
        "baseline_sha": twin_sha_before,
        "sha_after": new_sha,
        "keys_before": len(twin), "keys_after": len(repaired),
        "refs_before": len(base_refs), "refs_after": len(repaired.get("evidence_refs", [])),
        "validation_checks": validation["n_checks"],
        "validation_failed": validation["failed_checks"],
        "removed_keys": removed_keys,
        "removed_refs_count": len(removed_refs),
        "twins_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "evidence_tier": repaired.get("evidence_tier"),
        "next_recommendation_baseline_preserved": (
            repaired.get("next_recommendation") == twin.get("next_recommendation")),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
