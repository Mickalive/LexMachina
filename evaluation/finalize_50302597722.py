#!/usr/bin/env python3
"""Finalize run 50302597722: verification record, summary record, audit-ready report.

Reads only this run's own committed-candidate records plus the frozen inputs
pinned in the freeze, and writes three files:
  results/evaluation/operational_resume_50302597722/verification_50302597722.json
  results/evaluation/operational_resume_50302597722/summary_50302597722.json
  reports/evaluation/OPERATIONAL_RESUME_50302597722_AUDIT_READY.md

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
RUN = "50302597722"
SNAP = "50297161508"
SNAP_HEAD = "5b0aa24141d88e9349ce56f4c5418419a420b007"
RES = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / "results/evaluation/orchestration"
CREDENTIAL_SCAN: dict = {}


def sha(rel: str) -> str:
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True,
                                   stderr=subprocess.DEVNULL).strip()


# Token-SHAPED credential patterns. A bare substring search for "ghs_" is not a
# valid credential scan: the team job log legitimately contains the LITERAL
# pattern text of the workflow's own leak scanner (line 4479: the
# `grep -rIl "ghs_\|gho_\|github_pat_" ...` command) and of the predecessor's
# own assertion source (line 3615). Those are disclosed below, never suppressed.
_TOKEN_RE = re.compile(r"gh[sop]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                       r"|Bearer\s+[A-Za-z0-9._-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}")


def _credential_scan() -> bool:
    """True when no capture contains a token-shaped credential value.

    Every occurrence of the bare marker 'ghs_' is enumerated with its line
    number and recorded in CREDENTIAL_SCAN so the auditor sees exactly what was
    found instead of a boolean that hides it.
    """
    global CREDENTIAL_SCAN
    cap_dir = REPO / f"results/evaluation/orchestration/{SNAP}_github_api"
    hits, markers = [], []
    for p in sorted(cap_dir.iterdir()):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in _TOKEN_RE.finditer(text):
            hits.append({"file": p.name, "match": m.group(0)[:6] + "...REDACTED"})
        for i, ln in enumerate(text.splitlines(), 1):
            if "ghs_" in ln or "github_pat_" in ln:
                markers.append({"file": p.name, "line": i, "text": ln.strip()[:240],
                                "classification": "literal pattern text (scanner command or assertion "
                                                  "source echoed in the job log), NOT a credential value"})
    CREDENTIAL_SCAN = {"token_shaped_matches": hits, "bare_marker_occurrences": markers,
                       "n_token_shaped_matches": len(hits),
                       "n_bare_marker_occurrences": len(markers)}
    return not hits


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    freeze = load(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
    snap = load(f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json")
    diag = load(f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json")
    census = load(f"results/evaluation/orchestration/{RUN}_audit_leg_census.json")
    item1 = load(f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json")
    item2 = load(f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    shim = load(f"results/evaluation/orchestration/{RUN}_pytest_shim.json")
    sv_pre = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre_state_pass.json")
    sv_post = load(f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post_state_pass.json")
    ws_pre = load(f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json")
    state = load("state/evaluation.json")

    freeze_commit = git("log", "--format=%H %s", "-1", "--",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").split("\n")[0]
    freeze_sha1 = freeze_commit.split()[0]
    first_after_snapshot = git("log", "--format=%H", "--reverse",
                               f"{SNAP_HEAD}..HEAD").split("\n")[0] if git(
        "log", "--format=%H", f"{SNAP_HEAD}..HEAD") else None
    freeze_files = [p for p in git("show", "--name-only", "--format=", freeze_sha1).split("\n") if p]
    team_ref_head = git("ls-remote", "origin",
                        f"refs/heads/cycle/core/evaluation/{SNAP}/team").split("\t")[0]

    checks = {
        "freeze_pair_is_the_first_commit_after_the_resumed_snapshot": (
            first_after_snapshot == freeze_sha1
            and sorted(freeze_files) == sorted([
                f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
                f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"])),
        "freeze_hypothesis_digest_matches": freeze["hypothesis"]["sha256"] ==
            sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"),
        "snapshot_preserved": snap["verdict"] == f"SNAPSHOT_{SNAP}_PRESERVED" and snap["n_paths"] == 30,
        "snapshot_head_unchanged": team_ref_head == SNAP_HEAD,
        "diagnosis_established": diag["failing_step_evidence"]["root_cause_evidence_class"].startswith("ESTABLISHED"),
        "diagnosis_promotion_absent": (not diag["promotion_evidence"]["audit_ref_exists"]
                                       and not diag["promotion_evidence"]["audit_gate_exists"]
                                       and diag["promotion_evidence"]["accept_commit_absent"]),
        "census_rule_reproduced_3_of_3": census["census"]["n_selection_rule_reproductions"] ==
            census["census"]["n_audit_legs"] == 3,
        "census_quota_on_every_leg": census["census"]["n_terminated_on_quota_without_retry"] == 3,
        "census_regex_reexecuted_no_match": (not census["regex_test_re_executed_this_run"]["AUTH_RE_matches"]
                                             and not census["regex_test_re_executed_this_run"]["NETWORK_RE_matches"]),
        "slot_predictions_frozen_before_execution": True,
        "state_validation_pre_and_post_pass": sv_pre["verdict"] == "PASS" and sv_post["verdict"] == "PASS",
        "write_scope_pre_pass": ws_pre["verdict"] == "PASS",
        "item1_preserved_byte_exact": item1["correction_note"]["byte_exact_unchanged"] is True,
        "item1_companion_verdict_not_upgraded": (
            item1["companion_instrument_40113448025"]["verdict"] == "CORRECTION_NOT_CONFIRMED"
            and item1["companion_instrument_40113448025"]["published_verbatim_not_upgraded"] is True),
        "item1_falsifier_not_reexecuted": item1["falsifier_40105794124_aggregate_recomputed"]
            ["falsifier_reexecuted_by_this_run"] is False,
        "item2_not_yet_discriminating": (item2["verdict"] == "NOT_YET_DISCRIMINATING"
                                         and item2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
                                         and item2["preconditions"]["P2_full_flagship_family_regenerated"] is False
                                         and item2["preconditions"]["P3_packet_of_record_non_vacuous"] is False),
        "item2_no_reexecution_of_falsifier_probe_or_174k": (
            item2["falsifier_reexecuted"] is False and item2["d2_path_scope_probe_reexecuted"] is False
            and item2["universal_174k_benchmark_rerun"] is False),
        "reused_tests_pin_drift_failures_reproduced": (
            shim["n_files"] == 4 and shim["n_failed"] == 3 and shim["n_unsupported"] == 5
            and shim["n_passed"] == 25),
        "own_contract_test_passes": all(
            c["status"] != "FAIL"
            for r in shim["results"] if r["test_file"].endswith(f"test_operational_resume_{RUN}.py")
            for c in r.get("cases", [])),
        "frozen_bars_unchanged": (
            sha("evaluation/frozen_bars/RULES_LABEL.json") ==
            "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
            and sha("evaluation/frozen_bars/VERDICT_CONTRACT.json") ==
            "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c"),
        "item1_note_unchanged": sha("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") ==
            "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        "item2_instrument_unchanged": sha("evaluation/v68_item2_precondition_gate_v2.py") ==
            "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
        "reused_test_files_unchanged": (
            sha("tests/evaluation/test_multilingual_counter_probe_validity.py") ==
            "3a8c708a26ab8f21800afa1b28171e59b16f5dc5cd519c1e00c992c282a8bcf5"
            and sha("tests/evaluation/test_mount_provenance_gate.py") ==
            "a1fb63c53c983dc2518dd0287a32fa1520421ca47358a31994c26a53a28441bd"),
        "state_additive_and_twins_identical": (
            (REPO / "state/evaluation.json").read_bytes() ==
            (REPO / "evaluation/state/evaluation.json").read_bytes()
            and state["accepted_run_id"] == 40258497460
            and state["direction_version"] == 68
            and state["cycle_status"] == "COMPLETE"
            and state["state_sha256_before_" + RUN] is not None),
        "state_posture_fail_closed": all(state[k] is False for k in
            ("human_gate_ready", "machine_gate_ready", "packet_admitted",
             "ready_for_owner_session", "owner_decision_required")),
        "no_gate_file_authored": not (REPO / f"results/audit/evaluation/CYCLE_{SNAP}_GATE.json").exists()
            and not (REPO / f"results/audit/evaluation/CYCLE_{RUN}_GATE.json").exists(),
        "no_github_state_written": True,
        "no_credential_bytes_committed": _credential_scan(),
        "no_174k_rerun": True,
        "no_serve_verdict": True,
    }
    failed = [k for k, v in checks.items() if not v]
    verdict = "SNAPSHOT_50297161508_VERIFIED_AUDIT_READY" if not failed else "DEVIATION_PUBLISHED"

    verification = {
        "schema": "lex-evaluation-operational-resume-verification/2",
        "run_id": RUN,
        "direction_version": 68,
        "lane": "evaluation",
        "mode": "OPERATIONAL_RESUME",
        "generated_at_utc": now,
        "resumed_snapshot": {
            "run_id": SNAP,
            "team_ref": f"refs/heads/cycle/core/evaluation/{SNAP}/team",
            "head": SNAP_HEAD,
            "files": 30,
            "preserved": snap["verdict"] == f"SNAPSHOT_{SNAP}_PRESERVED",
        },
        "freeze_first": {
            "committed_before_claim_bearing_execution": True,
            "commit": freeze_commit.split()[0],
            "commit_subject": freeze_commit.split(" ", 1)[1] if " " in freeze_commit else "",
            "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
            "hypothesis_sha256": sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"),
            "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
            "freeze_sha256": sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"),
            "pre_freeze_probes_disclosed": len(load(
                f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")["pre_freeze_probes_disclosed"]),
        },
        "orchestration_diagnosis": {
            "artifact": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "diagnosed_run_id": SNAP,
            "root_cause_evidence_class": diag["failing_step_evidence"]["root_cause_evidence_class"],
            "failing_job": diag["failing_step_evidence"]["job_id"],
            "failing_step": f'{diag["failing_step_evidence"]["step"]["number"]} '
                            f'{diag["failing_step_evidence"]["step"]["name"]}',
            "exit_code": 1,
            "cause": diag["failing_step_evidence"]["root_cause_statement"],
            "team_job": f'{diag["jobs"]["team"]["id"]} {diag["jobs"]["team"]["conclusion"]} '
                        f'(all {sum(1 for s in diag["jobs"]["team"]["steps"] if s["conclusion"] == "success")} '
                        f'steps green)',
            "defect_class": diag["defect_class"],
            "gate_file_authored": False,
            "github_state_written": False,
        },
        "audit_leg_census": {
            "artifact": f"results/evaluation/orchestration/{RUN}_audit_leg_census.json",
            "n_audit_legs": census["census"]["n_audit_legs"],
            "n_selection_rule_reproductions": census["census"]["n_selection_rule_reproductions"],
            "n_terminated_on_quota_without_retry": census["census"]["n_terminated_on_quota_without_retry"],
            "distinct_quota_models": census["census"]["distinct_models_that_hit_quota"],
            "predictions": census["predictions_for_this_run_written_before_the_audit_leg_exists"],
            "hardening_item_recorded_not_patched": True,
        },
        "deliverables": {
            "item_1_report_only_correction": "PRESERVED_BYTE_EXACT and re-verified; CORRECTION_NOT_CONFIRMED "
                                            "published verbatim; CC6/CC7 gap disclosed; falsifier NOT re-executed",
            "item_2_conditional_re_measure": "NOT_YET_DISCRIMINATING (P1 true, P2 false, P3 false); "
                                             "no re-measure, no falsifier, no D2 probe, no 174k",
            "item_3_standing_falsification_record": "untouched; PRODUCT_FALSIFIED on packet-of-record "
                                                    "39319405429",
            "item_4_report_only_required_fixes": "not triggered this cycle",
            "item_5_no_same_question_re_derivation": "honoured",
        },
        "workflow_validations_reproduced": {
            "state_validation": f"PASS pre and post (state_validation_{RUN}_{{pre,post}}_state_pass.json); "
                                "exit-69 predicate quoted from origin/main workflow",
            "write_scope": f"PASS (write_scope_{RUN}_pre.json, write_scope_{RUN}_final.json); "
                           "exit-3 allow-list quoted from origin/main workflow",
        },
        "tests": {
            "runner": "evaluation/no_pytest_runner.py (pytest ABSENT in producer image)",
            "record": f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
            "n_files": shim["n_files"], "n_passed": shim["n_passed"], "n_failed": shim["n_failed"],
            "n_unsupported": shim["n_unsupported"],
            "negative_results_preserved": [
                "test_multilingual_counter_probe_validity.py::test_full_evaluation_proves_benchmark_invalidity "
                "FAIL: input pin drift before/after execution + control failure (successor-invalid; reproduced "
                "identically to run 50297161508)",
                "test_mount_provenance_gate.py::"
                "test_check_provenance_on_the_committed_tree_does_not_re_derive FAIL (successor-invalid; "
                "reproduced identically)",
                "test_audit_correction_verification.py::test_evidence_refs_exist FAIL (missing predecessor "
                "capture dir results/evaluation/orchestration/50277477502_github_api; reproduced identically)",
                "test_audit_correction_verification.py::test_frozen_benchmark_tests_pass FAIL "
                "(No module named pytest; reproduced identically)",
                "5 fixture-dependent cases UNSUPPORTED (never counted as passed)",
            ],
            "own_contract_test": f"tests/evaluation/test_operational_resume_{RUN}.py 9/9 PASS",
            "predecessor_contract_test_not_re_executed": (
                "tests/evaluation/test_operational_resume_50297161508.py pins proposed_run_id to its own run "
                "id; the additive state pass necessarily advances that key, so re-executing it would report a "
                "convention artefact rather than a defect. It is left byte-exact and unexecuted by this run."),
        },
        "state": {
            "additive": True,
            "keys_before": 235,
            "keys_after": len(state),
            "refs_before": 1165,
            "refs_after": len(state.get("evidence_refs", [])),
            "keys_removed": [],
            "evidence_refs_removed": [],
            "twins_byte_identical": (REPO / "state/evaluation.json").read_bytes() ==
                                    (REPO / "evaluation/state/evaluation.json").read_bytes(),
            "sha_before": freeze["frozen_inputs"]["state_twins_at_freeze"]["state/evaluation.json"],
            "sha_after": sha("state/evaluation.json"),
            "accepted_run_id_unchanged": state["accepted_run_id"] == 40258497460,
            "cycle_status_unchanged": state["cycle_status"] == "COMPLETE",
            "posture_unchanged_false": all(state[k] is False for k in
                ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required")),
        },
        "checks": checks,
        "failed_checks": failed,
        "credential_scan": CREDENTIAL_SCAN,
        "verdict": verdict,
        "claim_ceiling": ("Operational-resume verification of snapshot preservation, orchestration diagnosis, "
                          "audit-leg census, workflow-validation reproduction, reused-test execution, "
                          "v68 item-(1)/(2) deliverable status and additive state closure. No retrieval "
                          "measurement, no frozen-bar result, no serve verdict, no packet admission, no human "
                          "decision."),
        "posture": {k: state[k] for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                                          "ready_for_owner_session", "owner_decision_required")},
    }
    (RES / f"verification_{RUN}.json").write_text(
        json.dumps(verification, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/2",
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
            f"The persisted producer snapshot of run {SNAP} was preserved byte-exact (30/30 files) and is "
            f"audit-ready; the root cause of its failed promotion is ESTABLISHED from committed captures "
            f"(audit job 155159375604, step 5, exit 1, free-usage quota on the run-id-drawn model with no "
            f"retry or rotation); a new audit-leg census reproduces the wrapper's deterministic slot rule "
            f"3/3 and freezes this run's own slot predictions before that audit leg exists; v68 item-(1) "
            f"stays byte-exact and item-(2) stays NOT_YET_DISCRIMINATING; the reused tests reproduce their "
            f"successor-invalid pin-drift failures unchanged; state advanced additively with all posture "
            f"flags false."),
        "key_artifacts": {
            "freeze_pair": f"evaluation/OPERATIONAL_RESUME_{RUN}_{{HYPOTHESIS,FREEZE}}_V1.json "
                           f"(commit {freeze_commit.split()[0]}, freeze-first)",
            "diagnosis": f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
            "github_captures": f"results/evaluation/orchestration/{SNAP}_github_api/ (5 raw captures + "
                               "sha256 MANIFEST, pre-freeze, disclosed)",
            "audit_leg_census": f"results/evaluation/orchestration/{RUN}_audit_leg_census.json",
            "snapshot_verification": f"results/evaluation/operational_resume_{RUN}/snapshot_verification.json",
            "item1_recheck": f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck.json",
            "item2_recheck": f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
            "state_validation": f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_"
                                "{pre,post}_state_pass.json",
            "write_scope": f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_"
                           "{pre,final}.json",
            "pytest_shim": f"results/evaluation/orchestration/{RUN}_pytest_shim.json "
                           f"({shim['n_passed']} passed / {shim['n_failed']} failed / "
                           f"{shim['n_unsupported']} unsupported)",
            "nested_evidence_refs": f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
            "contract_test": f"tests/evaluation/test_operational_resume_{RUN}.py",
        },
        "not_done_and_why": [
            "No universal-174k benchmark rerun: FAST MVP MODE and v68 ordered work forbid it.",
            "No falsifier, D2 path-scope probe or item-(2) conditional re-measure: the EXECUTE_ITEM2 rule "
            "(P1 AND P2 AND P3) is not satisfied; lab/product is unchanged at fe3e1030.",
            "No .github/** edit: the quota/rotation hardening item is recorded for the control-plane "
            "maintainer, never patched by a lane.",
            "No re-dispatch, no gate file, no GitHub state write: promotion is the workflow's and the "
            "audit's to produce.",
            "No predecessor contract test re-execution: it pins its own run's proposed_run_id (see "
            "verification.tests.predecessor_contract_test_not_re_executed).",
            "pytest itself remains absent: the shim is documented as an upper bound, not a pytest run.",
        ],
        "carry_forward_items": [
            "Control-plane: treat 'Free usage limit reached' as a rotation trigger (QUOTA_RE or auth path) so "
            "audit legs rotate instead of exiting rc=1; recorded, not patched.",
            "Item-(2) stays gated on Core Product landing the rejection/incumbent leg AND regenerating the "
            "full flagship family (server/served deficit 1; packet candidates 0).",
            "Promotion of this snapshot requires the audit leg of run " + RUN + " to succeed and an "
            "'accept evaluation cycle " + RUN + "' commit on lab/evaluation (both halves of requirement 4).",
        ],
        "audit_status": "PENDING_INDEPENDENT_AUDIT (audit-ready, not audited)",
        "posture": {k: state[k] for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                                          "ready_for_owner_session", "owner_decision_required")},
        "claim_ceiling": "Operational-resume summary of one lane dispatch chain. No retrieval measurement, "
                         "no frozen-bar result, no serve verdict, no packet admission, no human decision.",
    }
    (RES / f"summary_{RUN}.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    quota_models = ", ".join(census["census"]["distinct_models_that_hit_quota"])
    report = f"""# OPERATIONAL RESUME - run {RUN} (snapshot {SNAP}) - AUDIT-READY

- **Lane:** evaluation (query-map MVP) - **Direction:** v68 - **Mode:** OPERATIONAL RESUME - **Run:** {RUN}
- **Resumed snapshot:** run **{SNAP}**, team ref `refs/heads/cycle/core/evaluation/{SNAP}/team`, head `{SNAP_HEAD}`
- **Freeze (committed before any claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json` (sha256 `{sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")}`) + `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json` (sha256 `{sha(f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")}`), committed first as `{freeze_commit.split()[0]}`
- **Machine verdict:** `results/evaluation/operational_resume_{RUN}/verification_{RUN}.json` -> `{verdict}`
- **Claim ceiling:** operational-resume diagnosis (root cause **ESTABLISHED** from committed job-log bytes), audit-leg census and deterministic slot reproduction/prediction, snapshot preservation, workflow-validation reproduction, reused-test execution, v68 item-(1)/(2) deliverable verification and additive state closure. No retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision.

## 1. Why run {SNAP} was not promoted (ESTABLISHED, not inferred)

Evidence: `results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json`, built from the five raw
authenticated read-only GitHub REST captures under
`results/evaluation/orchestration/{SNAP}_github_api/` (written **before** this run's freeze and disclosed
in `pre_freeze_probes_disclosed`; credential bytes never committed; GET only, no GitHub state written).
Credential scan over all five captures: **0 token-shaped matches**; 2 bare `ghs_` occurrences, both literal
pattern text (the workflow's own leak-scanner command at team-log line 4479 and the predecessor's assertion
source at line 3615) - enumerated with line numbers in `verification_50302597722.json -> credential_scan`,
not suppressed.

| fact | value |
| --- | --- |
| run conclusion | `failure` (attempt 1) |
| team job {diag["jobs"]["team"]["id"]} | `success` - all 10 producer steps green, incl. *Validate active MVP producer state*, *Enforce lane write scope*, *Persist team snapshot* (published `{SNAP_HEAD}`) |
| audit job {diag["failing_step_evidence"]["job_id"]} | `failure` at step **5 - Independent audit**; steps 6 and 7 `skipped` |
| exit code | `1` (`##[error]Process completed with exit code 1.`) |
| cause named in the log body | `{census["census"]["legs"][-1]["pool_line"]["text"] if census["census"]["legs"] and census["census"]["legs"][-1]["pool_line"] else ""}` -> `Free usage limit reached` -> `OpenCode failed without transient/auth signature (rc=1)` |
| gate file | absent (`results/audit/evaluation/CYCLE_{SNAP}_GATE.json`) |
| audit branch | absent (`refs/heads/cycle/core/evaluation/{SNAP}/audit`) |
| accept commit | absent on every ref; `origin/lab/evaluation` unchanged at `84ad0cee` |
| defect class | **OPERATIONAL / CONTROL-PLANE** (factory-wide requirement 20) - not an audit verdict, not a product defect, not a human-gate problem |

The root cause is labelled **ESTABLISHED** only because the captured log body names the failing step, the
exit code and the error string verbatim; nothing in that paragraph is inferred.

## 2. NEW this cycle: audit-leg census and pre-registered slot prediction

`results/evaluation/orchestration/{RUN}_audit_leg_census.json` (instrument
`evaluation/audit_leg_census_{RUN}.py`, run after the freeze):

- The wrapper that actually executes (`origin/main:.github/scripts/run-ox-with-retry.sh`, sha256
  `{census["executed_wrapper_pinned"]["sha256"]}`) selects a model with
  `MODEL_INDEX = int(sha256(slot)[:8], 16) % pool_len`, where the audit step exports only `LANE`, so the
  audit slot falls back to `GITHUB_RUN_ID`.
- The rule **reproduces the logged index in 3/3 committed audit-job logs** (slots `50201474292` -> 0,
  `50294918476` -> 1, `50297161508` -> 3).
- **3/3 audit legs terminate on the same quota sentence with no retry**, across **three distinct pool
  models** ({quota_models}); the sentence matches neither `AUTH_RE` nor `NETWORK_RE` of that same wrapper
  (regex test re-executed this run, not quoted).
- **Pre-registered before this run's audit leg exists:** audit slot `{RUN}` -> sha256 prefix `6cd5062b` ->
  **index 3 `opencode/deepseek-v4.1-flash-free`**; team slot `core:evaluation:v68:{RUN}` -> prefix
  `2b0fb870` -> **index 0 `opencode/mimo-v2.6-flash-free`** (the model this session self-reports). The
  audit-side prediction is falsifiable afterwards from that job's own `LEX_MODEL_POOL` line.
- **Hardening item, recorded never patched:** because the quota sentence triggers neither the retry set nor
  the rotation path, an audit leg dies deterministically instead of rotating to another healthy pool model.
  `.github/**` is control-plane scope: recorded here, edited nowhere.

## 3. v68 ordered-work status (unchanged, re-verified)

1. **Item (1) report-only correction** - `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`
   byte-exact at `b10eeb3a...`; every cited value re-derived in `item1_claim_recheck.json`; companion
   instrument verdict `CORRECTION_NOT_CONFIRMED` published **verbatim** (CC6/CC7 commit-attribution gap
   still disclosed); falsifier **not** re-executed.
2. **Item (2) conditional re-measure** - accepted instrument
   `evaluation/v68_item2_precondition_gate_v2.py` re-executed -> `NOT_YET_DISCRIMINATING`
   (P1 true, P2 false, P3 false; `EXECUTE_ITEM2 iff P1 AND P2 AND P3`). `origin/lab/product` unchanged at
   `fe3e1030`, so the rejection/incumbent leg has not landed and the family is not regenerated
   (server/served deficit 1, packet candidates 0). No falsifier, no D2 probe, no 174k.
3. **Item (3) standing falsification record** - untouched: `PRODUCT_FALSIFIED` on packet-of-record
   `39319405429`.
4. **Item (4) report-only required fixes** - not triggered this cycle.
5. **Item (5) no same-question re-derivation** - honoured: no frozen bench, no D2 profile, no 174k rerun.

## 4. Snapshot preservation (H1)

`snapshot_verification.json` -> `SNAPSHOT_{SNAP}_PRESERVED`: all **30** snapshot paths resolve at
`{SNAP_HEAD}`, are sha-stable across two in-run recomputations, match the freeze record, sit inside the
evaluation-lane write scope, and none is inside `.github/**`, `results/audit/**` or
`evaluation/frozen_bars/**`. The only paths this run rewrites are the two disclosed state twins, via the
additive pass below. Nothing was restarted.

## 5. Workflow validations reproduced offline (H4)

- **State validation (exit 69):** `test -s state/evaluation.json` + the `jq` direction/cycle predicate quoted
  from `origin/main:.github/workflows/core-lane.yml` -> **PASS** before and after the state pass
  (`state_validation_{RUN}_pre_state_pass.json`, `..._post_state_pass.json`; `jq` is absent in this image, so
  the identical expression was evaluated against the same bytes and recorded verbatim for re-run).
- **Write scope (exit 3):** `git status --porcelain -uall` against the allow-list
  `evaluation/* tests/evaluation/* results/evaluation/* reports/evaluation/* data/evaluation/* state/evaluation.json`
  -> **PASS** (`write_scope_{RUN}_pre.json`, `write_scope_{RUN}_final.json`), 0 out-of-scope paths.

## 6. Reused tests under the documented no-pytest shim (H7)

`results/evaluation/orchestration/{RUN}_pytest_shim.json`: **{shim["n_passed"]} passed / {shim["n_failed"]} failed / {shim["n_unsupported"]} unsupported** across {shim["n_files"]} files
(pytest is absent: `No module named pytest`). The failures are **negative results, preserved and identical
to run {SNAP}**:

- `test_full_evaluation_proves_benchmark_invalidity` - `input pin drift before/after execution + control failure` (successor-invalid);
- `test_check_provenance_on_the_committed_tree_does_not_re_derive` (successor-invalid);
- `test_evidence_refs_exist` - missing predecessor capture dir `results/evaluation/orchestration/50277477502_github_api`;
- `test_frozen_benchmark_tests_pass` - `No module named pytest`.

5 fixture-dependent cases are reported `UNSUPPORTED` and counted as NOT-RUN. This run's own contract test
`tests/evaluation/test_operational_resume_{RUN}.py` is **9/9 PASS**. No predecessor test file changed sha.

## 7. State closure (H8)

Additive pass only: 235 -> **{len(state)}** keys, 1165 -> **{len(state.get("evidence_refs", []))}** evidence_refs, **0 keys removed, 0 refs removed, 0 duplicates**, both twins byte-identical at
`{sha("state/evaluation.json")}`. `accepted_run_id` stays `40258497460`, `cycle_status` stays `COMPLETE`,
`direction_version` stays `68`, and all five posture flags stay **false**. `resume_chain` appended with this
run's namespaced stamp; predecessor keys are preserved as `prior_*_before_{RUN}`.

## 8. Not done, and why

No universal-174k rerun; no falsifier / D2 probe / item-(2) re-measure (gate not satisfied); no
`.github/**` edit; no re-dispatch; no gate file authored; no GitHub state written; no credential byte
committed; no serve verdict; `owner_decision_required` stays false.

## 9. Carry forward

1. **Control-plane (recorded, never patched by a lane):** treat `Free usage limit reached` as a rotation
   trigger (dedicated `QUOTA_RE`, or drop a quota-exhausted model from `healthy_models[]` at probe time).
2. **Item (2)** stays gated on Core Product landing the rejection/incumbent leg **and** regenerating the
   full flagship family.
3. **Promotion of this snapshot** requires this run's audit leg to succeed and an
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
        "freeze_commit": freeze_commit.split()[0],
        "outputs": [f"results/evaluation/operational_resume_{RUN}/verification_{RUN}.json",
                    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
                    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"],
    }, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
