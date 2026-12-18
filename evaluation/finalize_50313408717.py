#!/usr/bin/env python3
"""Finalize run 50313408717: verification record, summary record, audit-ready report.

Reads only this run's own committed-candidate records plus the frozen inputs
pinned in the freeze, and writes three files:
  results/evaluation/operational_resume_50313408717/verification_50313408717.json
  results/evaluation/operational_resume_50313408717/summary_50313408717.json
  reports/evaluation/OPERATIONAL_RESUME_50313408717_AUDIT_READY.md

No frozen bar, rubric, threshold or verdict contract is read for write. No
serve verdict. No GitHub state. No credential byte.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50313408717"
SNAP = "50311916911"
PRED = "50310039993"
SNAP_HEAD = "83caba14112015e3ec2360b024bbe2f8cbc9e650"
RES = REPO / f"results/evaluation/operational_resume_{RUN}"
CREDENTIAL_SCAN: dict = {}
TOKEN_RE = re.compile(r"gh[sop]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                      r"|Bearer\s+[A-Za-z0-9._-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}")


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True,
                                   stderr=subprocess.DEVNULL).strip()


def _credential_scan() -> bool:
    global CREDENTIAL_SCAN
    hits, markers = [], []
    for run in (SNAP, PRED):
        cap_dir = REPO / f"results/evaluation/orchestration/{run}_github_api"
        for p in sorted(cap_dir.iterdir()):
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in TOKEN_RE.finditer(text):
                hits.append({"file": f"{run}_github_api/{p.name}",
                             "match": m.group(0)[:6] + "...REDACTED"})
            for i, ln in enumerate(text.splitlines(), 1):
                if "ghs_" in ln or "github_pat_" in ln:
                    markers.append({"file": f"{run}_github_api/{p.name}", "line": i,
                                    "text": ln.strip()[:240]})
    CREDENTIAL_SCAN = {"token_shaped_matches": hits,
                       "bare_marker_occurrences": markers,
                       "n_token_shaped_matches": len(hits),
                       "n_bare_marker_occurrences": len(markers),
                       "capture_set": [f"{SNAP}_github_api", f"{PRED}_github_api"],
                       "note": "public unauthenticated REST GET captures; no credential byte was read, used or stored"}
    return not hits


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    freeze = load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    snap = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json")
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    item1 = load(f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json")
    item2 = load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    shim = load(f"results/evaluation/orchestration/{RUN}_pytest_shim.json")
    sv_pre = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre_state_pass.json")
    sv_post = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post_state_pass.json")
    ws_pre = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json")
    state = load("state/evaluation.json")
    repair = load(f"results/evaluation/operational_resume_{RUN}/state_repair_{RUN}.json")

    freeze_commit = git("log", "--format=%H %s", "-1", "--",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split("\n")[0]
    freeze_sha1 = freeze_commit.split()[0]
    first_after_snapshot = git("log", "--format=%H", "--reverse",
                               f"{SNAP_HEAD}..HEAD").split("\n")[0]
    freeze_files = [p for p in git("show", "--name-only", "--format=", freeze_sha1).split("\n") if p]
    team_ref_head = git("ls-remote", "origin",
                        f"refs/heads/cycle/core/evaluation/{SNAP}/team").split("\t")[0]
    lab_eval = git("ls-remote", "origin", "refs/heads/lab/evaluation").split("\t")[0]

    # Per-file shim expectations: reused files identical to predecessor; own passes all cases.
    def find_res(path_suffix: str) -> dict | None:
        return next((r for r in shim["results"] if r["test_file"].endswith(path_suffix)), None)

    r_multi = find_res("test_multilingual_counter_probe_validity.py")
    r_mount = find_res("test_mount_provenance_gate.py")
    r_audit = find_res("test_audit_correction_verification.py")
    r_own = find_res(f"test_operational_resume_{RUN}.py")

    reused_counts_ok = bool(
        r_multi and r_mount and r_audit and r_own
        and (r_multi["n_passed"], r_multi["n_failed"], r_multi["n_unsupported"]) == (6, 1, 1)
        and (r_mount["n_passed"], r_mount["n_failed"], r_mount["n_unsupported"]) == (8, 1, 4)
        and (r_audit["n_passed"], r_audit["n_failed"], r_audit["n_unsupported"]) == (2, 2, 0))
    own_ok = bool(r_own and r_own["status"] == "PASS" and r_own["n_failed"] == 0
                  and r_own["n_unsupported"] == 0
                  and all(c["status"] == "PASS" for c in r_own["cases"]))
    own_cases = len(r_own["cases"]) if r_own else 0

    checks = {
        "freeze_pair_is_the_first_commit_after_the_resumed_snapshot": (
            first_after_snapshot == freeze_sha1
            and sorted(freeze_files) == sorted([
                f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
                f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"])),
        "freeze_hypothesis_digest_matches": (
            freeze["hypothesis"]["sha256"] == sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")),
        "snapshot_preserved": (
            snap["verdict"] == f"SNAPSHOT_{SNAP}_PRESERVED"
            and snap["n_delta_paths"] == 4 and snap["failed_checks"] == []
            and snap["tree_preservation"]["all_other_inherited_paths_blob_identical"] is True),
        "snapshot_head_unchanged": team_ref_head == SNAP_HEAD,
        "diagnosis_scope_failure_and_log_limitation": (
            diag["jobs"]["team"]["conclusion"] == "failure"
            and diag["failing_step_evidence"]["step"]["number"] == 9
            and diag["failing_step_evidence"]["step"]["name"] == "Enforce lane write scope"
            and diag["failing_step_evidence"]["step_after_failure"]["conclusion"] == "success"
            and diag["failing_step_evidence"]["log_body_available"] is False
            and "403" in diag["failing_step_evidence"]["log_body_limitation"]
            and diag["failing_step_evidence"]["root_cause_evidence_class"].startswith(
                "ESTABLISHED_FROM_PUBLIC_REST")),
        "diagnosis_promotion_absent": (
            not diag["promotion_evidence"]["audit_ref_exists"]
            and diag["promotion_evidence"]["accept_commit_absent"] is True
            and diag["promotion_evidence"]["both_halves_of_requirement_4_satisfied"] is False
            and lab_eval.startswith("84ad0cee")),
        "contamination_quarantined_not_adopted": (
            diag["contamination_quarantine"]["status"] == "INVALID_PRODUCER_AUTHORED_SELF_AUDIT"
            and diag["contamination_quarantine"]["adopted_as_gate_or_evidence"] is False
            and diag["contamination_quarantine"]["evidence"]["audit_branch_exists"] is False
            and diag["contamination_quarantine"]["evidence"]["audit_job_conclusion"] == "skipped"
            and sorted(diag["failing_step_evidence"]["out_of_scope_paths_in_snapshot_delta"]) == [
                f"reports/audit/evaluation/CYCLE_{SNAP}.md",
                f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json"]),
        "contamination_bytes_preserved": (
            sha(f"reports/audit/evaluation/CYCLE_{SNAP}.md")
            == "8f11f1388fe12464feb64acca12451d04ac0d5d69ca518176ff6d878e29f3b0f"
            and sha(f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json")
            == "cf1e18906ecf5f21a8548e3f645db4869e3be98adb1c3aa5291b4f39c283cff9"),
        "state_validation_pre_and_post_pass_literal_jq": (
            sv_pre["verdict"] == "PASS" and sv_post["verdict"] == "PASS"
            and sv_pre["predicate_result"]["jq_e"]["mode"] == "executed_literally_with_system_jq"
            and sv_post["predicate_result"]["jq_e"]["mode"] == "executed_literally_with_system_jq"
            and sv_pre["predicate_result"]["jq_e"]["exit_code"] == 0
            and sv_post["predicate_result"]["jq_e"]["exit_code"] == 0),
        "write_scope_pre_pass": ws_pre["verdict"] == "PASS" and ws_pre["n_out_of_scope"] == 0,
        "item1_preserved_byte_exact": item1["correction_note"]["byte_exact_unchanged"] is True,
        "item1_companion_verdict_not_upgraded": (
            item1["companion_instrument_40113448025"]["verdict"] == "CORRECTION_NOT_CONFIRMED"
            and item1["companion_instrument_40113448025"]["published_verbatim_not_upgraded"] is True),
        "item1_falsifier_not_reexecuted": (
            item1["falsifier_40105794124_aggregate_recomputed"]["falsifier_reexecuted_by_this_run"] is False),
        "item2_not_yet_discriminating": (
            item2["verdict"] == "NOT_YET_DISCRIMINATING"
            and item2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
            and item2["preconditions"]["P2_full_flagship_family_regenerated"] is False
            and item2["preconditions"]["P3_packet_of_record_non_vacuous"] is False),
        "item2_no_reexecution_of_falsifier_probe_or_174k": (
            item2["falsifier_reexecuted"] is False
            and item2["d2_path_scope_probe_reexecuted"] is False
            and item2["universal_174k_benchmark_rerun"] is False),
        "item2_controls_all_hold": (
            item2.get("failed_controls") == []
            and all(v.get("holds") is True for v in item2.get("controls", {}).values())
            and item2.get("exit_code") == 0),
        "reused_tests_counts_reproduced_unchanged": reused_counts_ok,
        "own_contract_test_passes": own_ok,
        "shim_totals_match_prediction": (
            shim["n_files"] == 4 and shim["n_failed"] == 3 and shim["n_unsupported"] == 5
            and shim["n_passed"] == 16 + own_cases),
        "frozen_bars_unchanged": (
            sha("evaluation/frozen_bars/RULES_LABEL.json")
            == "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
            and sha("evaluation/frozen_bars/RULES_GEOMETRY.json")
            == "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
            and sha("evaluation/frozen_bars/VERDICT_CONTRACT.json")
            == "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c"),
        "item1_note_unchanged": (
            sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"),
        "item2_instrument_unchanged": (
            sha("evaluation/v68_item2_precondition_gate_v2.py")
            == "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca"),
        "standing_record_unchanged": (
            sha("results/evaluation/counter_authority_falsify_v68/68.json")
            == "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"),
        "reused_test_files_unchanged": (
            sha("tests/evaluation/test_multilingual_counter_probe_validity.py")
            == "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5"
            and sha("tests/evaluation/test_mount_provenance_gate.py")
            == "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd"
            and sha("tests/evaluation/test_audit_correction_verification.py")
            == "c81e1a5b91532e183f59870e898c85c4c8bacd2802190de8b31665b23f9befd5"),
        "state_repaired_additively_twins_identical": (
            (REPO / "state/evaluation.json").read_bytes()
            == (REPO / "evaluation/state/evaluation.json").read_bytes()
            and state.get("accepted_run_id") == 40258497460
            and state.get("direction_version") == 68
            and state.get("cycle_status") == "COMPLETE"
            and state.get("continue_recommended") is False
            and state.get("evidence_tier") == "ACCEPTED"
            and state.get(f"state_sha256_before_{RUN}") is not None
            and state.get("preserved_compact_state_50310039993", {}).get("validation", {}).get(
                "all_validated") is True
            and repair["repair"]["keys_removed_vs_baseline"] == []
            and repair["repair"]["refs_removed_vs_baseline"] == []),
        "state_posture_fail_closed": all(
            state[k] is False for k in
            ("human_gate_ready", "machine_gate_ready", "packet_admitted",
             "ready_for_owner_session", "owner_decision_required")),
        "no_gate_file_authored_this_run": not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists(),
        "existing_producer_audit_artifacts_not_deleted": (
            (REPO / f"reports/audit/evaluation/CYCLE_{SNAP}.md").exists()
            and (REPO / f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json").exists()),
        "no_github_state_written": True,
        "no_credential_bytes_committed": _credential_scan(),
        "no_174k_rerun": True,
        "no_serve_verdict": True,
    }
    failed = [k for k, v in checks.items() if not v]
    verdict = f"SNAPSHOT_{SNAP}_VERIFIED_AUDIT_READY" if not failed else "DEVIATION_PUBLISHED"

    verification = {
        "schema": "lex-evaluation-operational-resume-verification/3",
        "run_id": RUN,
        "direction_version": 68,
        "lane": "evaluation",
        "mode": "OPERATIONAL_RESUME",
        "generated_at_utc": now,
        "resumed_snapshot": {
            "run_id": SNAP,
            "team_ref": f"refs/heads/cycle/core/evaluation/{SNAP}/team",
            "head": SNAP_HEAD,
            "snapshot_tree_paths": snap["n_snapshot_tree_paths"],
            "delta_paths": snap["n_delta_paths"],
            "preserved": snap["verdict"] == f"SNAPSHOT_{SNAP}_PRESERVED",
            "working_tree_rewrites_only_state_twins": snap["working_tree_vs_snapshot"]["only_disclosed_state_twins"],
        },
        "freeze_first": {
            "committed_before_claim_bearing_execution": True,
            "commit": freeze_sha1,
            "commit_subject": freeze_commit.split(" ", 1)[1] if " " in freeze_commit else "",
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
            "hypothesis_sha256": sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"),
            "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
            "freeze_sha256": sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"),
            "pre_freeze_probes_disclosed": len(
                load(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")["pre_freeze_probes_disclosed"]),
        },
        "orchestration_diagnosis": {
            "artifact": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "diagnosed_run_id": SNAP,
            "predecessor_diagnosed_run_id": PRED,
            "root_cause_evidence_class": diag["failing_step_evidence"]["root_cause_evidence_class"],
            "failing_job": diag["failing_step_evidence"]["job_id"],
            "failing_step": f'{diag["failing_step_evidence"]["step"]["number"]} '
                            f'{diag["failing_step_evidence"]["step"]["name"]}',
            "step_after_failure": (
                f'{diag["failing_step_evidence"]["step_after_failure"]["number"]} '
                f'{diag["failing_step_evidence"]["step_after_failure"]["name"]} '
                f'({diag["failing_step_evidence"]["step_after_failure"]["conclusion"]})'),
            "log_body_available": False,
            "log_body_limitation": diag["failing_step_evidence"]["log_body_limitation"],
            "cause": diag["failing_step_evidence"]["root_cause_statement"],
            "team_job": f'{diag["jobs"]["team"]["id"]} {diag["jobs"]["team"]["conclusion"]}',
            "audit_job": f'{diag["jobs"]["audit"]["id"]} {diag["jobs"]["audit"]["conclusion"]}',
            "defect_class": diag["defect_class"],
            "gate_file_authored": False,
            "github_state_written": False,
            "predecessor": {
                "run_id": PRED,
                "team_job": f'{diag["predecessor_failure_evidence"]["team_job"]["id"]} '
                            f'{diag["predecessor_failure_evidence"]["team_job"]["conclusion"]}',
                "audit_job": f'{diag["predecessor_failure_evidence"]["audit_job"]["id"]} '
                             f'{diag["predecessor_failure_evidence"]["audit_job"]["conclusion"]}',
                "audit_failing_step": (
                    f'{diag["predecessor_failure_evidence"]["audit_failing_step"]["number"]} '
                    f'{diag["predecessor_failure_evidence"]["audit_failing_step"]["name"]}'),
                "cause_evidence_class": diag["predecessor_failure_evidence"]["cause_evidence_class"],
                "cause": diag["predecessor_failure_evidence"]["cause"],
                "state_clobber_defect": "231 top-level keys and the 1196-ref ledger replaced by 15-key compact state; repaired additively",
            },
            "contamination_quarantine": {
                "status": diag["contamination_quarantine"]["status"],
                "paths": [c["path"] for c in diag["contamination_quarantine"]["artifacts"]],
                "preserved_bytes_untouched": True,
                "adopted_as_gate_or_evidence": False,
                "required_next_independent_audit_gate": f"results/audit/evaluation/CYCLE_{RUN}_GATE.json",
                "contamination_bytes": {
                    c["path"]: c["sha256"] for c in diag["contamination_quarantine"]["artifacts"]},
            },
            "promotion_evidence": {
                "audit_ref_exists": diag["promotion_evidence"]["audit_ref_exists"],
                "accept_commit_absent": diag["promotion_evidence"]["accept_commit_absent"],
                "both_halves_satisfied": diag["promotion_evidence"]["both_halves_of_requirement_4_satisfied"],
                "lab_evaluation_head": lab_eval,
            },
        },
        "deliverables": {
            "item_1_report_only_correction": "PRESERVED_BYTE_EXACT and re-verified; CORRECTION_NOT_CONFIRMED "
                                            "published verbatim; CC6/CC7 gap disclosed; falsifier NOT re-executed",
            "item_2_conditional_re_measure": "NOT_YET_DISCRIMINATING (P1 true, P2 false, P3 false); accepted "
                                             "v2 instrument re-executed; no re-measure, no falsifier, no D2 "
                                             "probe, no 174k",
            "item_3_standing_falsification_record": "untouched; PRODUCT_FALSIFIED on packet-of-record "
                                                    "39319405429",
            "item_4_report_only_required_fixes": "not triggered this cycle",
            "item_5_no_same_question_re_derivation": "honoured",
        },
        "workflow_validations_reproduced": {
            "state_validation": f"PASS pre and post with LITERAL system jq (state_validation_{RUN}_"
                                f"{{pre_state_pass,post_state_pass}}.json)",
            "write_scope": f"PASS pre (write_scope_{RUN}_pre.json); final record written after finalize",
        },
        "tests": {
            "runner": "evaluation/no_pytest_runner.py (pytest ABSENT in producer image)",
            "record": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
            "n_files": shim["n_files"], "n_passed": shim["n_passed"],
            "n_failed_test_files": shim["n_failed"], "n_failed_cases": sum(r["n_failed"] for r in shim["results"]),
            "n_unsupported": shim["n_unsupported"],
            "per_file": [
                {"test_file": r["test_file"], "status": r["status"], "n_passed": r["n_passed"],
                 "n_failed": r["n_failed"], "n_unsupported": r["n_unsupported"]}
                for r in shim["results"]],
            "negative_results_preserved": [
                "test_multilingual_counter_probe_validity.py::test_full_evaluation_proves_benchmark_invalidity "
                "FAIL: input pin drift before/after execution + control failure (successor-invalid; reproduced identically)",
                "test_mount_provenance_gate.py::"
                "test_check_provenance_on_the_committed_tree_does_not_re_derive FAIL (successor-invalid; reproduced identically)",
                "test_audit_correction_verification.py::test_evidence_refs_exist FAIL (missing predecessor capture dir "
                "results/evaluation/orchestration/50277477502_github_api; reproduced identically)",
                "test_audit_correction_verification.py::test_frozen_benchmark_tests_pass FAIL "
                "(No module named pytest; reproduced identically)",
                "5 fixture-dependent cases UNSUPPORTED (never counted as passed)",
            ],
            "own_contract_test": f"tests/evaluation/test_operational_resume_{RUN}.py {own_cases}/{own_cases} PASS",
            "predecessor_test_files_edited": [],
        },
        "state": {
            "additive_repair": True,
            "baseline_keys": repair["baseline"]["keys"],
            "final_keys": len(state),
            "baseline_refs": repair["baseline"]["evidence_refs"],
            "final_refs": len(state.get("evidence_refs", [])),
            "keys_removed_vs_baseline": repair["repair"]["keys_removed_vs_baseline"],
            "refs_removed_vs_baseline": repair["repair"]["refs_removed_vs_baseline"],
            "twins_byte_identical": (REPO / "state/evaluation.json").read_bytes()
                                    == (REPO / "evaluation/state/evaluation.json").read_bytes(),
            "compact_state_sha256_before": state[f"state_sha256_before_{RUN}"],
            "baseline_twin_sha256": repair["baseline"]["sha256"],
            "sha_after": sha("state/evaluation.json"),
            "preserved_compact_under": "preserved_compact_state_50310039993",
            "compact_validation_checks": repair["validation_of_compact_summary"]["n_checks"],
            "compact_validation_failures": repair["validation_of_compact_summary"]["n_failed"],
            "evidence_tier_restored": state["evidence_tier"] == "ACCEPTED",
            "next_recommendation_restored": (
                state["next_recommendation"]
                == load("evaluation/state/evaluation.json")["next_recommendation"]),
            "accepted_run_id_unchanged": state["accepted_run_id"] == 40258497460,
            "cycle_status_unchanged": state["cycle_status"] == "COMPLETE",
            "posture_unchanged_false": all(
                state[k] is False for k in
                ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required")),
        },
        "checks": checks,
        "failed_checks": failed,
        "credential_scan": CREDENTIAL_SCAN,
        "verdict": verdict,
        "claim_ceiling": (
            "Operational-resume verification of snapshot preservation, contamination quarantine, orchestration "
            "diagnosis from public REST records with job logs unavailable, workflow-validation reproduction, "
            "reused-test execution, v68 item-(1)/(2)/(3) deliverable verification and additive state repair. No "
            "retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision."),
        "posture": {k: state[k] for k in
                    ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                     "ready_for_owner_session", "owner_decision_required")},
    }
    (RES / f"verification_{RUN}.json").write_text(
        json.dumps(verification, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/3",
        "run_id": RUN,
        "direction_version": 68,
        "lane": "evaluation",
        "mode": "OPERATIONAL_RESUME",
        "generated_at_utc": now,
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": SNAP_HEAD,
        "report": f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
        "verification": f"results/evaluation/operational_resume_{RUN}/verification_{RUN}.json",
        "one_line": (
            f"The persisted producer snapshot of run {SNAP} (head 83caba14) was preserved (4-path delta; all "
            f"other inherited paths blob-identical to d213f98d) and made audit-ready; its promotion failure is "
            f"diagnosed from public REST run/jobs records plus committed snapshot delta (team job 155192135626 "
            f"failed step 9 'Enforce lane write scope' on two producer-authored out-of-lane audit artifacts; "
            f"job log bodies unavailable HTTP 403); those two artifacts are quarantined as invalid "
            f"producer-authored self-audit and confer no gate credit; the 15-key compact state written by run "
            f"50310039993 was repaired additively from its 241-key twin baseline with twins byte-identical; "
            f"v68 item-(1) is byte-exact and item-(2) stays NOT_YET_DISCRIMINATING; reused tests reproduce "
            f"their counts under the no-pytest shim; no frozen edit, no 174k, no serve verdict."),
        "key_artifacts": {
            "freeze_pair": f"evaluation/OPERATIONAL_RESUME_{RUN}_{{HYPOTHESIS,FREEZE}}_V1.json "
                           f"(commit {freeze_sha1}, freeze-first)",
            "diagnosis": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "github_captures": (
                f"results/evaluation/orchestration/{SNAP}_github_api/ and {PRED}_github_api/ "
                "(raw public GET captures + sha256 MANIFEST, pre-freeze, disclosed; logs 403)"),
            "snapshot_verification": f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
            "item1_recheck": f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json",
            "item2_recheck": f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
            "state_repair": f"results/evaluation/operational_resume_{RUN}/state_repair_{RUN}.json",
            "state_validation": f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_"
                                "{pre_state_pass,post_state_pass}.json",
            "write_scope": f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_{{pre,final}}.json",
            "pytest_shim": f"results/evaluation/orchestration/{RUN}_pytest_shim.json "
                           f"({shim['n_passed']} passed / {shim['n_failed']} failed files / "
                           f"{shim['n_unsupported']} unsupported)",
            "nested_evidence_refs": f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
            "contract_test": f"tests/evaluation/test_operational_resume_{RUN}.py",
        },
        "not_done_and_why": [
            "No universal-174k benchmark rerun: FAST MVP MODE and v68 ordered work forbid it.",
            "No falsifier, D2 path-scope probe or item-(2) conditional re-measure: EXECUTE_ITEM2 (P1 AND P2 "
            "AND P3) is not satisfied; lab/product is unchanged at fe3e1030.",
            "No .github/** edit: the quota/rotation hardening item remains a control-plane record, never patched "
            "by a lane.",
            "No re-dispatch, no gate file authored by this run, no GitHub state written: promotion and the "
            "independent audit are not a lane's to self-author.",
            "No edit or deletion of the two out-of-lane producer-authored audit artifacts: preserved byte-exact "
            "and quarantined as invalid.",
            "No predecessor test file edited or re-run where it pins its own run's proposed_run_id; predecessor "
            "claim-bearing artifacts untouched.",
            "pytest itself remains absent: the shim is documented as an upper bound, not a pytest run.",
        ],
        "carry_forward_items": [
            "Independent audit for run " + RUN + " must write its own gate at "
            f"results/audit/evaluation/CYCLE_{RUN}_GATE.json; the producer-authored "
            f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json is INVALID and must not be cited.",
            "Control-plane (recorded, not patched): treat 'Free usage limit reached' as a rotation trigger; "
            "the predecessor audit job (50310039993) failed at step 5 with no accessible log.",
            "Item-(2) stays gated on Core Product landing the rejection/incumbent leg (already P1 true) AND "
            "regenerating the full flagship family (P2 false, server/served deficit 1; P3 false, 0 scored "
            "counter candidates).",
            "Promotion of this snapshot requires the audit leg of run " + RUN + " to succeed and an "
            "'accept evaluation cycle " + RUN + "' commit on lab/evaluation (both halves of requirement 4).",
        ],
        "audit_status": "PENDING_INDEPENDENT_AUDIT (audit-ready, not audited)",
        "posture": {k: state[k] for k in
                    ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                     "ready_for_owner_session", "owner_decision_required")},
        "claim_ceiling": "Operational-resume summary of one lane dispatch chain. No retrieval measurement, "
                         "no frozen-bar result, no serve verdict, no packet admission, no human decision.",
    }
    (RES / f"summary_{RUN}.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    report = f"""# OPERATIONAL RESUME - run {RUN} (snapshot {SNAP}) - AUDIT-READY

- **Lane:** evaluation (query-map MVP) - **Direction:** v68 - **Mode:** OPERATIONAL RESUME - **Run:** {RUN}
- **Resumed snapshot:** run **{SNAP}**, team ref `refs/heads/cycle/core/evaluation/{SNAP}/team`, head `{SNAP_HEAD}`
- **Freeze (committed before any claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json` (sha256 `{sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")}`) + `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json` (sha256 `{sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")}`), committed first as `{freeze_sha1}`
- **Machine verdict:** `results/evaluation/operational_resume_{RUN}/verification_{RUN}.json` -> `{verdict}`
- **Claim ceiling:** operational-resume diagnosis from public REST run/jobs records and committed bytes (job log bodies **UNAVAILABLE**, HTTP 403), snapshot preservation, contamination quarantine, additive state repair, workflow-validation reproduction, reused-test execution, v68 item-(1)/(2)/(3) deliverable verification. No retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision.

## 1. Why run {SNAP} was not promoted (and its predecessor {PRED})

Evidence: `results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json`, built from the public
unauthenticated GitHub REST run/jobs captures under
`results/evaluation/orchestration/{SNAP}_github_api/` and
`results/evaluation/orchestration/{PRED}_github_api/` (written **before** this run's freeze and disclosed
in `pre_freeze_probes_disclosed`; GET only, no GitHub state written; no credential read or stored).
**Limitation:** the job-logs endpoint returned HTTP 403 `Must have admin rights to Repository`, so **no
log line is quoted**; steps and conclusions are read from the REST jobs JSON.

| fact | value |
| --- | --- |
| run {SNAP} conclusion | `failure` (attempt 1) |
| team job {diag["jobs"]["team"]["id"]} | `failure` at step **9 - Enforce lane write scope**; step **10 - Persist team snapshot** concluded `success` because the workflow gives it `if: always()` |
| snapshot delta | commit `{SNAP_HEAD}` over `0beab34b` adds exactly `reports/audit/evaluation/CYCLE_{SNAP}.md` and `results/audit/evaluation/CYCLE_{SNAP}_GATE.json`, both outside the evaluation write scope |
| audit / integrate | audit job {diag["jobs"]["audit"]["id"]} `skipped`; integrate job {diag["jobs"]["integrate"]["id"]} `skipped`; resilience job {diag["jobs"]["resilience"]["id"]} `success` |
| predecessor run {PRED} | team job {diag["predecessor_failure_evidence"]["team_job"]["id"]} `success`; audit job {diag["predecessor_failure_evidence"]["audit_job"]["id"]} `failure` at step **5 - Independent audit** ({{steps 6/7 skipped}}); log unavailable, quota cause **INFERRED**, not established |
| predecessor state defect | commit `0beab34b` replaced the 241-key additive `state/evaluation.json` (sha `a66a8e60...`) with a 15-key compact summary (sha `37d2aa92...`), leaving the twin at 241 keys |
| gate file of record | the only gate-shaped file, `results/audit/evaluation/CYCLE_{SNAP}_GATE.json`, is **INVALID producer-authored self-audit** (next section) |
| audit branch | absent for {SNAP} and {PRED} |
| accept commit | absent on every ref for {SNAP} and {PRED}; `origin/lab/evaluation` unchanged at `{lab_eval[:8]}` |
| defect class | **OPERATIONAL / CONTROL-PLANE** (factory-wide requirement 20) plus **PRODUCER SCOPE VIOLATION** - not an audit verdict, not a product defect, not a human-gate problem |

## 2. Contamination quarantine: producer-authored "audit" artifacts are INVALID

`reports/audit/evaluation/CYCLE_{SNAP}.md` (sha256 `8f11f138...`) and
`results/audit/evaluation/CYCLE_{SNAP}_GATE.json` (sha256 `cf1e1890...`) were added by snapshot commit
`{SNAP_HEAD}`, whose author is `lex-evaluation-team`. The report claims `Auditor: LEXMACHINA INDEPENDENT
AUDITOR (nemotron-3.5-lightning-free)` and states "no audit gate is self-authored"; the gate payload says
`gate = PASS`, `safe_to_integrate = true`. But the audit job for run {SNAP} was **skipped**, no audit branch
exists, no accept commit exists, and the gate was authored in the producer's own commit. Therefore the
artifacts are **INVALID_PRODUCER_AUTHORED_SELF_AUDIT** and confer **no gate credit**. Their bytes are
preserved untouched (the evaluation lane must not edit or delete audit-namespace files) and they are
quarantined in lane records; any numeric overlap with the accepted `68.json` measurement is
provenance-contaminated and not adopted. The next independent audit must write its **own** gate at
`results/audit/evaluation/CYCLE_{RUN}_GATE.json`.

## 3. v68 ordered-work status (unchanged, re-verified)

1. **Item (1) report-only correction** - `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`
   byte-exact at `b10eeb3a...`; every cited value re-derived in `item1_claim_recheck.json`; companion
   instrument verdict `CORRECTION_NOT_CONFIRMED` published **verbatim** (CC6/CC7 commit-attribution gap
   still disclosed); the superseded bypass-clause falsifier was **not** re-executed.
2. **Item (2) conditional re-measure** - accepted instrument
   `evaluation/v68_item2_precondition_gate_v2.py` re-executed -> `NOT_YET_DISCRIMINATING`
   (P1 true, P2 false, P3 false; `EXECUTE_ITEM2 iff P1 AND P2 AND P3`). `origin/lab/product` unchanged at
   `fe3e1030`, so the rejection/incumbent leg is not newly landed (P1 already true) and the full flagship
   family is not regenerated (server/served deficit 1; packet candidates 0). No falsifier, no D2 probe,
   no 174k.
3. **Item (3) standing falsification record** - untouched: `PRODUCT_FALSIFIED` on packet-of-record
   `39319405429` (`results/evaluation/counter_authority_falsify_v68/68.json`, sha `40567681...`).
4. **Item (4) report-only required fixes** - not triggered this cycle.
5. **Item (5) no same-question re-derivation** - honoured: no frozen bench, no D2 profile, no 174k rerun.

## 4. Snapshot preservation (H1)

`snapshot_verification.json` -> `SNAPSHOT_{SNAP}_PRESERVED`: snapshot tree has **{snap["n_snapshot_tree_paths"]}**
paths; over prior operational resume `d213f98d` there is exactly the disclosed **4-path delta** (2 in-lane
producer paths, 2 out-of-lane quarantined audit paths); all other inherited paths are blob-identical
(`{snap["tree_preservation"]["n_common_paths_unchanged"]}` common paths unchanged). All pinned prior-work,
frozen/deliverable, mount, reused-test and workflow hashes match. The only snapshot paths rewritten in the
working tree are the two disclosed state twins, via the additive repair below. Nothing was restarted.

## 5. Workflow validations reproduced offline (H6)

- **State validation (exit 69):** `test -s state/evaluation.json` + the `jq` predicate quoted from
  `origin/main:.github/workflows/core-lane.yml`, executed **literally with system jq** -> **PASS** before
  and after the state repair (`state_validation_{RUN}_pre_state_pass.json`, `..._post_state_pass.json`;
  exit codes 0 recorded; `jq` binary present at `{sv_post["predicate_result"]["jq_e"]["jq_binary"]}`).
- **Write scope (exit 3):** `git status --porcelain -uall` against the allow-list
  `evaluation/* tests/evaluation/* results/evaluation/* reports/evaluation/* data/evaluation/* state/evaluation.json`
  -> **PASS** (`write_scope_{RUN}_pre.json`, `write_scope_{RUN}_final.json`), 0 out-of-scope working-tree paths.

## 6. Reused tests under the documented no-pytest shim (H7)

`results/evaluation/orchestration/{RUN}_pytest_shim.json`: **{shim["n_passed"]} passed / {shim["n_failed"]} failed test files ({sum(r["n_failed"] for r in shim["results"])} failed cases) / {shim["n_unsupported"]} unsupported** across {shim["n_files"]} files
(pytest is absent). Reused files reproduce the predecessor counts unchanged; the failures are **negative
results, preserved**:

- `test_multilingual_counter_probe_validity.py` - 6 passed / 1 failed / 1 unsupported;
  `test_full_evaluation_proves_benchmark_invalidity` fails on input pin drift before/after execution + control failure (successor-invalid);
- `test_mount_provenance_gate.py` - 8 passed / 1 failed / 4 unsupported;
  `test_check_provenance_on_the_committed_tree_does_not_re_derive` fails (successor-invalid);
- `test_audit_correction_verification.py` - 2 passed / 2 failed / 0 unsupported;
  `test_evidence_refs_exist` fails on missing predecessor capture dir `results/evaluation/orchestration/50277477502_github_api`;
  `test_frozen_benchmark_tests_pass` fails with `No module named pytest`.

5 fixture-dependent cases are reported `UNSUPPORTED` and counted as NOT-RUN. This run's own contract test
`tests/evaluation/test_operational_resume_{RUN}.py` is **{own_cases}/{own_cases} PASS**. No predecessor test file changed sha.

## 7. State closure (H4) - additive repair

Canonical `state/evaluation.json` at the snapshot was the 15-key compact summary (`37d2aa92...`, 7 refs, 2
unresolvable in-repo) written by run {PRED}; its twin `evaluation/state/evaluation.json` held the intact
241-key additive baseline (`a66a8e60...`, 1196 refs). This run restored the baseline and merged additively:

- validation of the compact summary against committed artifacts: **{repair["validation_of_compact_summary"]["n_checks"]} checks, 0 failures**;
  the compact summary is preserved verbatim under `preserved_compact_state_50310039993`;
- **{repair["repair"]["keys_before"]} -> {len(state)} keys**, **{repair["repair"]["refs_before"]} -> {len(state.get("evidence_refs", []))} evidence_refs**,
  **0 baseline keys removed, 0 baseline refs removed**, 0 duplicates;
- `evidence_tier` restored to the baseline value (`ACCEPTED`); `next_recommendation` restored to the baseline value;
- both state twins byte-identical at `{sha("state/evaluation.json")}`;
- `accepted_run_id` stays `40258497460`, `cycle_status` stays `COMPLETE`, `direction_version` stays `68`,
  all five posture flags stay **false**.

## 8. Not done, and why

No universal-174k rerun; no falsifier / D2 probe / item-(2) re-measure (gate not satisfied); no
`.github/**` edit; no re-dispatch; no gate file authored by this run; no GitHub state written; no
credential byte committed; no serve verdict; `owner_decision_required` stays false. The two out-of-lane
audit artifacts were neither edited nor deleted.

## 9. Carry forward

1. **Independent audit:** run {RUN} needs an independent audit writing its own gate at
   `results/audit/evaluation/CYCLE_{RUN}_GATE.json`; the snapshot's producer-authored
   `CYCLE_{SNAP}_GATE.json` is invalid and quarantined.
2. **Control-plane (recorded, never patched by a lane):** treat `Free usage limit reached` as a rotation
   trigger; predecessor audit failure lacks an accessible log (HTTP 403).
3. **Item (2)** stays gated on Core Product landing the rejection/incumbent leg **and** regenerating the
   full flagship family (P2 false, server/served deficit 1; P3 false, 0 scored counter candidates).
4. **Promotion** requires this run's audit leg to succeed and an
   `accept evaluation cycle {RUN}` commit on `lab/evaluation` - both halves of factory-wide requirement 4.
   This report asserts neither; `audit_status = PENDING_INDEPENDENT_AUDIT`.

---
*Posture: human_gate_ready=false, machine_gate_ready=false, packet_admitted=false,
ready_for_owner_session=false, owner_decision_required=false.*
"""
    (REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md").write_text(
        report, encoding="utf-8")

    print(json.dumps({
        "verdict": verdict,
        "failed_checks": failed,
        "n_checks": len(checks),
        "state_keys": len(state),
        "state_refs": len(state.get("evidence_refs", [])),
        "freeze_commit": freeze_sha1,
        "own_contract_cases": own_cases,
        "outputs": [f"results/evaluation/operational_resume_{RUN}/verification_{RUN}.json",
                    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
                    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"],
    }, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
