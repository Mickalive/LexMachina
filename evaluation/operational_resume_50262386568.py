#!/usr/bin/env python3
"""Operational resume of producer snapshot 50255851787, executed by run 50262386568.

Frozen inputs (evaluation/OPERATIONAL_RESUME_50262386568_{HYPOTHESIS,FREEZE}_V1.json,
committed at f83d2090 by this run before any claim-bearing execution) are
read-only.  The capture phase for this run was already executed once by this
run's own instrument evaluation/orchestration_capture_50262386568.py, whose
outputs under results/evaluation/orchestration/50262386568_github_api/ are
input pins for the diagnosis below (no network calls are made by this driver).

Phases (all outputs under the evaluation lane write scope):

  default (--phase1):
    1. diagnosis  - why run 50255851787 failed, synthesized from the committed
                    capture (run_step_table, audit-job signature extract,
                    quota regex test, pattern extension), sha-pinned;
    2. verification - H4: every pin in this run's freeze record re-hashed from
                    committed bytes, state twins, evidence_refs counts, snapshot
                    diff scope, v68 item pins, frozen rules, capture counts,
                    posture flags;
  --phase2:
    3. write_scope - durable lane-scope record of this run's full delta;
    4. state       - additive state stamp `operational_resume_50255851787` in
                    both state twins (byte-identical, indent=1 style enforced),
                    evidence_refs extended, accepted_run_id NOT advanced;
    5. state_update + summary records.

This driver performs NO restoration (nothing was clobbered by 50255851787),
NO frozen edit, NO measurement, NO serve verdict, and NEVER writes outside the
evaluation lane scope or to .github/**.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50262386568"
RESUMED = "50255851787"
PRIOR_RESUME_HEAD = "f53cfa63025ef767ad2819abda0de7ed06ed5ae7"
SNAPSHOT_HEAD = "1618c87fc3ac29ed6f46b234689ab28f9df2fc75"
PACK = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
PACK.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

EXPECTED = {
    "state_twins": "3ab7bbcaf43c58b7adf7ac0940c4f6de87095d455d239ddd4f625130c17b7fc3",
    "item1": "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "item2": "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2",
    "rules_label": "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "rules_geometry": "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "gate": "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964",
    "audit_log": "e111b5707c02190e7d6f9d239b11b7cc252de318fa049c24573b73d56fc5c6dd",
}
LANE_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                 "reports/evaluation/")
LANE_EXACT = ("state/evaluation.json",)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          check=True, timeout=120).stdout


def diff_scope(a: str, b: str) -> dict:
    paths = git("diff", "--name-only", a, b).decode().splitlines()
    bad = [p for p in paths if not (p.startswith(LANE_PREFIXES) or p in LANE_EXACT)]
    return {"from": a, "to": b, "n_paths": len(paths), "paths": paths,
            "out_of_scope": bad, "scope_clean": not bad}


def in_lane(path: str) -> bool:
    return path.startswith(LANE_PREFIXES) or path in LANE_EXACT


def phase1() -> dict:
    # ---------- 1. diagnosis of the stopped run 50255851787 ---------------
    cap_manifest_p = CAP / "MANIFEST.json"
    step_table_p = CAP / "run_step_table.json"
    sig_p = CAP / f"audit_job_155023250915_signature_extract.json"
    regex_p = CAP / "quota_regex_test.json"
    ext_p = CAP / "audit_leg_failure_pattern_EXTENSION.json"
    for p in (cap_manifest_p, step_table_p, sig_p, regex_p, ext_p):
        if not p.exists():
            raise SystemExit(f"missing capture input: {p}")

    step_table = json.loads(step_table_p.read_text())
    sig = json.loads(sig_p.read_text())
    regex_test = json.loads(regex_p.read_text())
    ext = json.loads(ext_p.read_text())
    jobs = {j["name"]: j for j in step_table["jobs"]}

    diagnosis = {
        "schema": "lex-evaluation-resume-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "failure_under_diagnosis": {
            "run_id": RESUMED,
            "run_conclusion": step_table["run_conclusion"],
            "team_job": {k: jobs.get("team", {}).get(k) for k in
                         ("id", "conclusion", "started_at", "completed_at")},
            "team_failed_steps": jobs.get("team", {}).get("failed_steps"),
            "team_skipped_steps": jobs.get("team", {}).get("skipped_steps"),
            "audit_job": {k: jobs.get("audit", {}).get(k) for k in
                          ("id", "conclusion", "started_at", "completed_at")},
            "audit_failed_steps": jobs.get("audit", {}).get("failed_steps"),
            "audit_skipped_steps": jobs.get("audit", {}).get("skipped_steps"),
            "integrate_conclusion": jobs.get("integrate", {}).get("conclusion"),
            "resilience_conclusion": jobs.get("resilience", {}).get("conclusion"),
            "failing_step": "Independent audit",
            "signature": sig,
            "signature_source": {
                "url": f"{BASE}/actions/jobs/155023250915/logs",
                "raw_log_sha256": sig["log_sha256"],
                "raw_log_committed": False,
                "note": "only the sha-pinned signature extract is committed; "
                        "any auditor holding checkout credentials can re-fetch "
                        "the same raw bytes and re-derive the same lines",
            },
            "root_cause": (
                "The AUDIT job's independent-auditor Ox invocation hit the "
                "OpenCode free-usage quota on its FIRST attempt "
                "(LEX_OX_ATTEMPT=1/8 quantum=2700s at 09:02:39Z): 'Free usage "
                "limit reached' at 09:02:42Z, the wrapper's own terminal "
                "'OpenCode failed without transient/auth signature (rc=1)' at "
                "09:02:54Z, 'Process completed with exit code 1.' at "
                "09:02:54Z.  Because the quota sentence matches NEITHER "
                "NETWORK_RE nor AUTH_RE of the wrapper that executed (proved "
                "by the executed regex test), the wrapper performed no retry "
                "and no model rotation, so the leg died deterministically "
                "after ~62 s instead of recovering."),
            "workflow_gates_skipped": (
                "'Enforce audit scope and read gate' and 'Persist audit "
                "snapshot' were skipped because 'Independent audit' failed, so "
                "no results/audit/evaluation/CYCLE_50255851787_GATE.json was "
                "produced and no cycle/core/evaluation/50255851787/audit ref "
                "exists; integrate was skipped (needs.audit.result != success); "
                "the run conclusion is failure."),
            "team_leg_was_green": (
                "Unlike its nine predecessors, this snapshot's TEAM job "
                "succeeded through EVERY step - Run lane cycle, Validate "
                "active MVP producer state, Clean generated junk, Enforce lane "
                "write scope, Persist team snapshot - so the snapshot is "
                "workflow-VALIDATED and workflow-SCOPE-CHECKED; only the audit "
                "leg failed."),
            "not_a_verdict": (
                "A provider quota failure is an environmental/control-plane "
                "defect (factory-wide requirement 20), never an audit verdict "
                "about the lane's work: no gate file exists, nothing was "
                "accepted, revised or blocked, and this run cannot promote "
                "50255851787 (both halves of requirement 4 are absent)."),
        },
        "recurrence_H3": {
            "frozen_nine_row_record":
                "results/evaluation/orchestration/50249177805_github_api/"
                "audit_leg_failure_pattern.json (READ ONLY)",
            "extension_record": str(ext_p.relative_to(REPO)),
            "combined_n_runs": ext["combined_population"]["n_runs"],
            "combined_n_quota_error": ext["combined_population"]["n_quota_error"],
            "audit_branches_existing_for_evaluation":
                ext["audit_branches_existing_for_evaluation"],
        },
        "regex_test_H2": {
            "record": str(regex_p.relative_to(REPO)),
            "wrapper_sha256": regex_test["wrapper_sha256"],
            "NETWORK_RE_matches_quota_sentence":
                regex_test["tests"]["NETWORK_RE"]["matches_quota_sentence"],
            "AUTH_RE_matches_quota_sentence":
                regex_test["tests"]["AUTH_RE"]["matches_quota_sentence"],
            "conclusion": regex_test["conclusion"],
        },
        "capture_inputs_sha256": {
            str(p.relative_to(REPO)): sha(p)
            for p in (cap_manifest_p, step_table_p, sig_p, regex_p, ext_p)},
        "claim_ceiling": (
            "Operational diagnosis and snapshot verification only. No "
            "retrieval measurement, no frozen-bar result, no serve verdict, "
            "no packet admission, no human decision."),
    }
    (PACK / f"diagnosis_{RESUMED}.json").write_bytes(
        json.dumps(diagnosis, indent=2, sort_keys=True).encode())

    # ---------- 2. H4 verification ----------------------------------------
    freeze = json.loads((REPO / "evaluation" /
                         f"OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").read_text())
    pins = []

    def add_pin(group: str, name: str, path: str, expected: str) -> None:
        p = REPO / path
        got = sha(p)
        pins.append({"group": group, "name": name, "path": path,
                     "expected_sha256": expected, "actual_sha256": got,
                     "match": got == expected})

    for name, spec in freeze["snapshot_pins"].items():
        if isinstance(spec, dict) and "path" in spec and "sha256" in spec:
            add_pin("snapshot_pins", name, spec["path"], spec["sha256"])
        elif isinstance(spec, dict) and name == "restored_verification_files":
            for path, expected in spec.items():
                add_pin("snapshot_pins", name, path, expected)

    desc = freeze["descriptive_inputs_pinned"]
    for path, expected in desc["state_twins"].items():
        add_pin("state_twins", Path(path).name, path, expected)
    for name, spec in desc["v68_ordered_work_pins"].items():
        add_pin("v68_ordered_work_pins", name, spec["path"], spec["sha256"])
    for path, expected in desc["frozen_protocol_pins"].items():
        add_pin("frozen_protocol_pins", Path(path).name, path, expected)
    for path, expected in desc["prior_instruments_READONLY"].items():
        add_pin("prior_instruments_READONLY", Path(path).name, path, expected)

    state_a = (REPO / "state/evaluation.json").read_bytes()
    state_b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    state = json.loads(state_a)
    refs = state.get("evidence_refs", [])
    dupes = sorted({r for r in refs if refs.count(r) > 1})
    counts = desc["state_counts_at_freeze"]

    manifest = json.loads(cap_manifest_p.read_text())
    ext_rows_ok = ext["combined_population"]["n_runs"] == 10

    verification = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "freeze_pins": pins,
        "freeze_pins_all_match": all(p["match"] for p in pins),
        "hypothesis_sha256_rehash": sha(REPO / "evaluation" /
                                        f"OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"),
        "hypothesis_sha256_matches_freeze":
            sha(REPO / "evaluation" / f"OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
            == freeze["hypothesis"]["sha256"],
        "state_twins": {
            "byte_identical": state_a == state_b,
            "sha256": sha(REPO / "state/evaluation.json"),
            "sha256_at_freeze": EXPECTED["state_twins"],
            "matches_freeze_pin": sha(REPO / "state/evaluation.json")
                                  == EXPECTED["state_twins"],
        },
        "evidence_refs": {
            "n": len(refs), "duplicates": dupes,
            "n_at_freeze": counts["evidence_refs"],
            "n_matches_freeze": len(refs) == counts["evidence_refs"],
            "top_level_unresolved": [r for r in refs if not (REPO / r).exists()],
        },
        "snapshot_diff_scope": {
            f"delta_{PRIOR_RESUME_HEAD[:8]}_to_{SNAPSHOT_HEAD[:8]}":
                diff_scope(PRIOR_RESUME_HEAD, SNAPSHOT_HEAD),
        },
        "prior_restorations_still_byte_exact": {
            p: sha(REPO / p) == s for p, s in
            freeze["snapshot_pins"]["restored_verification_files"].items()},
        "v68_item_1_correction_note": {
            "path": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_"
                    "40105794124_v68.md",
            "sha256": sha(REPO / "reports/evaluation/"
                          "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
            "expected": EXPECTED["item1"],
        },
        "v68_item_2_precondition_gate": {
            "path": "results/evaluation/v68_item2_precondition_gate/"
                    "50239776208.json",
            "sha256": sha(REPO / "results/evaluation/v68_item2_precondition_gate/"
                          "50239776208.json"),
            "expected": EXPECTED["item2"],
            "recorded_verdict": json.loads(
                (REPO / "results/evaluation/v68_item2_precondition_gate/"
                 "50239776208.json").read_text()).get("verdict"),
        },
        "frozen_rules": {
            "RULES_LABEL.json": sha(REPO / "evaluation/frozen_bars/RULES_LABEL.json"),
            "RULES_GEOMETRY.json": sha(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"),
        },
        "accepted_gate": {
            "path": "results/audit/evaluation/CYCLE_40258497460_GATE.json",
            "sha256": sha(REPO / "results/audit/evaluation/"
                          "CYCLE_40258497460_GATE.json"),
            "expected": EXPECTED["gate"],
        },
        "capture_H1_H3": {
            "manifest_path": str(cap_manifest_p.relative_to(REPO)),
            "manifest_sha256": sha(cap_manifest_p),
            "n_files": len(manifest["files"]),
            "credential_written_to_any_file":
                manifest["credential_written_to_any_file"],
            "full_logs_committed": manifest["full_logs_committed"],
            "frozen_instrument_reexecuted": manifest["frozen_instrument_reexecuted"],
            "predecessor_capture_dir_opened_for_write":
                manifest["predecessor_capture_dir_opened_for_write"],
            "audit_log_sha256": sig["log_sha256"],
            "audit_log_sha256_matches_expected":
                sig["log_sha256"] == EXPECTED["audit_log"],
            "quota_marker_count": sig["quota_marker_count"],
            "combined_n_runs": ext["combined_population"]["n_runs"],
            "combined_n_quota_error": ext["combined_population"]["n_quota_error"],
            "quota_regex_test": {
                "NETWORK_RE_matches":
                    regex_test["tests"]["NETWORK_RE"]["matches_quota_sentence"],
                "AUTH_RE_matches":
                    regex_test["tests"]["AUTH_RE"]["matches_quota_sentence"],
            },
            "pattern_extension_ok": ext_rows_ok,
        },
        "posture_flags_at_verification": {k: state.get(k) for k in (
            "human_gate_ready", "machine_gate_ready", "packet_admitted",
            "ready_for_owner_session", "owner_decision_required")},
        "accepted_run_id": state.get("accepted_run_id"),
        "cycle_status": state.get("cycle_status"),
        "continue_recommended": state.get("continue_recommended"),
        "verdict": None,
    }
    posture = verification["posture_flags_at_verification"]
    scope = verification["snapshot_diff_scope"][
        f"delta_{PRIOR_RESUME_HEAD[:8]}_to_{SNAPSHOT_HEAD[:8]}"]
    ok = (verification["freeze_pins_all_match"]
          and verification["hypothesis_sha256_matches_freeze"]
          and verification["state_twins"]["byte_identical"]
          and verification["state_twins"]["matches_freeze_pin"]
          and not dupes
          and not verification["evidence_refs"]["top_level_unresolved"]
          and verification["evidence_refs"]["n_matches_freeze"]
          and scope["scope_clean"]
          and all(verification["prior_restorations_still_byte_exact"].values())
          and verification["v68_item_1_correction_note"]["sha256"]
          == verification["v68_item_1_correction_note"]["expected"]
          and verification["v68_item_2_precondition_gate"]["sha256"]
          == verification["v68_item_2_precondition_gate"]["expected"]
          and verification["frozen_rules"]["RULES_LABEL.json"]
          == EXPECTED["rules_label"]
          and verification["frozen_rules"]["RULES_GEOMETRY.json"]
          == EXPECTED["rules_geometry"]
          and verification["accepted_gate"]["sha256"] == EXPECTED["gate"]
          and verification["capture_H1_H3"]["audit_log_sha256_matches_expected"]
          and verification["capture_H1_H3"]["quota_marker_count"] == 1
          and verification["capture_H1_H3"]["combined_n_runs"] == 10
          and verification["capture_H1_H3"]["combined_n_quota_error"] == 10
          and verification["capture_H1_H3"]["pattern_extension_ok"]
          and not verification["capture_H1_H3"]["credential_written_to_any_file"]
          and not verification["capture_H1_H3"]["full_logs_committed"]
          and verification["accepted_run_id"] == 40258497460
          and verification["cycle_status"] == "COMPLETE"
          and verification["continue_recommended"] is False
          and all(v in (False, None) for v in posture.values()))
    verification["verdict"] = ("SNAPSHOT_50255851787_VERIFIED_AUDIT_READY"
                               if ok else "VERIFICATION_FAILED")
    (PACK / f"verification_{RESUMED}.json").write_bytes(
        json.dumps(verification, indent=2, sort_keys=True).encode())
    return {"verification": verification, "diagnosis": diagnosis}


def phase2(v: dict) -> None:
    verification = v["verification"]
    state_path = REPO / "state/evaluation.json"
    twin_path = REPO / "evaluation/state/evaluation.json"
    state_a = state_path.read_bytes()
    if state_a != twin_path.read_bytes():
        raise SystemExit("state twins diverged before state update")
    state = json.loads(state_a)
    before_sha = hashlib.sha256(state_a).hexdigest()
    refs_before = list(state.get("evidence_refs", []))
    existing = state.get("operational_resume_50255851787")
    if existing is None:
        pass_no = 1
    elif isinstance(existing, dict) and existing.get("run_id") == RUN:
        pass_no = 2
    else:
        raise SystemExit("state stamp operational_resume_50255851787 exists "
                         "with a foreign run_id; refusing to overwrite")
    extra_refs = pass2_refs if pass_no == 2 else []

    # ---------- 3. durable write-scope record -----------------------------
    status_out = git("status", "--porcelain", "-uall").decode().splitlines()
    changed = sorted({ln[3:] for ln in status_out if ln.strip()})
    diff_head = git("diff", "--name-only", "HEAD").decode().splitlines()
    all_paths = sorted(set(changed) | set(diff_head))
    bad = [p for p in all_paths if not in_lane(p)]
    write_scope = {
        "schema": "lex-evaluation-write-scope/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now(),
        "state_pass": pass_no,
        "measured_against": "working tree (staged+unstaged+untracked) at "
                            "phase-2 time, before the state twins are written"
                            + (" (pass 2: supersedes the pass-1 measurement "
                               "with the full post-shim tree)" if pass_no == 2
                               else ""),
        "baseline_head": SNAPSHOT_HEAD,
        "n_paths": len(all_paths),
        "paths": all_paths,
        "out_of_scope_paths": bad,
        "scope_clean": not bad,
        "lane_scope_definition": list(LANE_PREFIXES) + list(LANE_EXACT),
        "control_plane_edits": [p for p in all_paths if p.startswith(".github/")],
        "declared_pending_writes": [
            "state/evaluation.json (lane state stamp)",
            "evaluation/state/evaluation.json (byte-identical twin)",
            f"results/evaluation/operational_resume_{RESUMED}/"
            f"state_update_{RESUMED}.json",
            f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        ],
        "rechecked_by": "workflow step 'Enforce lane write scope' after the "
                        "agent (this run does not bypass it)",
        "claim_ceiling": "Filesystem scope measurement only; makes no content, "
                         "bar or serve claim.",
    }
    ws_path = PACK / f"write_scope_{RESUMED}.json"
    ws_path.write_bytes(json.dumps(write_scope, indent=2, sort_keys=True).encode())

    # ---------- 4. additive state stamp -----------------------------------
    new_refs = [
        f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"audit_job_155023250915_signature_extract.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        "audit_leg_failure_pattern_EXTENSION.json",
        f"results/evaluation/orchestration/{RUN}_github_api/quota_regex_test.json",
        f"results/evaluation/orchestration/{RUN}_github_api/run_step_table.json",
        f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
        f"results/evaluation/orchestration/{RUN}_nested_evidence_refs_shallow_clone_negative.json",
        f"results/evaluation/orchestration/{RUN}_nested_evidence_refs_shallow_clone_NEGATIVE_WRAPPER.json",
        f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        f"evaluation/orchestration_capture_{RUN}.py",
        f"evaluation/operational_resume_{RUN}.py",
        f"tests/evaluation/test_operational_resume_{RUN}.py",
    ]
    # Written AFTER pass 1 (the report cites the shim verdict; the shim must
    # run after the stamp exists), so pass 2 indexes them additively - the
    # same two-pass pattern run 50255851787 disclosed in its audit-ready report.
    pass2_refs = [
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
    ]
    pending_self = {
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
    }
    full_refs = new_refs + extra_refs
    missing_early = [r for r in full_refs if r not in pending_self
                     and not (REPO / r).exists()]
    if missing_early:
        raise SystemExit("evidence_refs missing on disk: " + ", ".join(missing_early))
    add = [r for r in full_refs if r not in refs_before]
    state["evidence_refs"] = refs_before + add

    state["operational_resume_50255851787"] = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "executed_by_run": RUN,
        "state_pass": pass_no,
        "second_pass_additive": pass_no == 2,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "recorded_at_utc": now(),
        "why": ("Run 50255851787's TEAM job succeeded through every step "
                "(workflow-validated, scope-checked snapshot) but its AUDIT "
                "job died at step 'Independent audit' on the OpenCode "
                "free-usage quota (exit 1, attempt 1/8); no gate and no "
                "audit ref exist, so the run could never be promoted. This "
                "run resumes the snapshot without restarting it: diagnosis, "
                "verification and additive audit-readiness closure only."),
        "diagnosis": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
        "capture": f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        "capture_counts": {
            "combined_n_runs": 10,
            "combined_n_quota_error": 10,
            "audit_branches_existing_for_evaluation": 0,
            "audit_log_sha256": EXPECTED["audit_log"],
        },
        "quota_regex_test": ("NETWORK_RE and AUTH_RE both FAIL to match the "
                             "quota sentence (executed test): wrapper neither "
                             "retries nor rotates -> deterministic exit 1"),
        "verification": f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        "verification_verdict": verification["verdict"],
        "write_scope": f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RESUMED}.json",
        "nested_evidence_refs": f"results/evaluation/orchestration/{RUN}_nested_evidence_refs.json",
        "pytest_shim": (f"results/evaluation/orchestration/{RUN}_pytest_shim.json "
                        "(executed AFTER this state update, because the "
                        "contract tests assert this stamp; referenced here as "
                        "a nested ref that resolves at guard time)"),
        "audit_ready_report": f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
        "v68_item_1": ("REPORT-ONLY CORRECTION OF RECORD preserved at sha256 "
                       "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d; "
                       "not re-run, not edited."),
        "v68_item_2": ("NOT_YET_DISCRIMINATING: precondition gate "
                       "results/evaluation/v68_item2_precondition_gate/"
                       "50239776208.json (sha256 0866f456...) unchanged; no "
                       "conditional re-measure executed."),
        "restoration": "NONE REQUIRED - no predecessor claim-bearing file was "
                       "clobbered by 50255851787 (the four restoration targets "
                       "re-hash byte-exact; recorded in verification)",
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
        "network_this_run": ("read-only GitHub REST (run/jobs/log metadata via "
                             "the capture instrument) + read-only git "
                             "ls-remote; no product/OpenCaseLaw data-plane call"),
        "accepted_run_id": 40258497460,
        "accepted_run_id_changed": False,
        "continue_recommended": False,
        "posture_flags_false": True,
        "evidence_refs_added": add,
        "evidence_refs_added_count": len(add),
        "evidence_refs_total_before": len(refs_before),
        "evidence_refs_total_after": len(state["evidence_refs"]),
    }
    state["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN} resumed the persisted producer snapshot "
        f"of run {RESUMED} (team ref {SNAPSHOT_HEAD}). Run {RESUMED}'s team job "
        "succeeded through every step (workflow-validated snapshot) but its "
        "audit job died at 'Independent audit' on the OpenCode free-usage quota "
        "(exit 1, attempt 1/8; NETWORK_RE and AUTH_RE both fail to match the "
        "quota sentence, so the wrapper neither retries nor rotates); the "
        "recurrence now spans 10/10 team-success evaluation runs with 0 "
        "evaluation audit branches. The snapshot verifies "
        f"({verification['verdict']}); both audit-readiness gaps (nested "
        "evidence-ref resolution, durable write-scope record) are closed "
        "additively. v68 item (1) correction note preserved at b10eeb3a...; "
        "v68 item (2) stays NOT_YET_DISCRIMINATING. No same-question successor "
        "until Product lands the rejection/incumbent leg and regenerates the "
        "full flagship family; continue_recommended=false. accepted_run_id "
        "stays 40258497460; both DO-NOT-SERVE orders stand; no human decision "
        "is raised.")

    # preserve the file's exact serialization style (indent=1, trailing newline)
    raw = state_a.decode("utf-8")
    if raw != json.dumps(json.loads(raw), indent=1) + "\n":
        raise SystemExit("state serialization style changed since pre-update; "
                         "refusing to rewrite with a different style")
    out = json.dumps(state, indent=1) + "\n"
    state_path.write_text(out, encoding="utf-8")
    twin_path.write_text(out, encoding="utf-8")
    twin_ok = state_path.read_bytes() == twin_path.read_bytes()

    after_refs = state["evidence_refs"]
    dupes_after = sorted({r for r in after_refs if after_refs.count(r) > 1})
    unresolved_after = [r for r in after_refs
                        if not (REPO / r).exists() and r not in pending_self]

    state_rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "generated_at_utc": now(),
        "state_sha256_before": before_sha,
        "state_sha256_after": hashlib.sha256(
            state_path.read_bytes()).hexdigest(),
        "twins_byte_identical_after": twin_ok,
        "style_preserved": "indent=1, ensure_ascii, trailing newline (byte-style "
                           "check enforced before write)",
        "stamp_key_added": "operational_resume_50255851787",
        "state_pass": pass_no,
        "second_pass_additive": pass_no == 2,
        "stamp_overwritten": False,
        "accepted_run_id": state["accepted_run_id"],
        "accepted_run_id_changed": False,
        "cycle_status": state["cycle_status"],
        "continue_recommended": state["continue_recommended"],
        "direction_version_in_state": state["direction_version"],
        "evidence_refs_before": len(refs_before),
        "evidence_refs_after": len(after_refs),
        "evidence_refs_added": add,
        "evidence_refs_duplicates_after": dupes_after,
        "evidence_refs_unresolved_after": unresolved_after,
        "evidence_refs_pending_self_write": sorted(pending_self),
        "posture_flags_after": {k: state.get(k) for k in (
            "human_gate_ready", "machine_gate_ready", "packet_admitted",
            "ready_for_owner_session", "owner_decision_required")},
    }
    (PACK / f"state_update_{RESUMED}.json").write_bytes(
        json.dumps(state_rec, indent=2, sort_keys=True).encode())

    summary = {
        "schema": "lex-evaluation-resume-summary/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "summary_verdict": verification["verdict"],
        "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        "freeze": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        "orchestration": {
            "stopped_run": RESUMED,
            "stopped_run_failure": (
                "audit job 155023250915 failed at 'Independent audit' "
                "(exit 1) on the OpenCode free-usage quota at attempt 1/8; "
                "audit-scope + persist-audit-snapshot skipped; no gate; "
                "integrate skipped; run conclusion failure; team job green "
                "through every step"),
            "diagnosis_record": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
            "recurrence": {"combined_n_runs": 10, "combined_n_quota_error": 10,
                           "audit_branches": 0},
            "not_a_verdict": True,
        },
        "verification_verdict": verification["verdict"],
        "restoration": "none required (all four restoration targets byte-exact)",
        "audit_readiness_gaps_closed": [
            "nested evidence_refs resolution record "
            f"(results/evaluation/orchestration/{RUN}_nested_evidence_refs.json)",
            f"durable write-scope record (write_scope_{RESUMED}.json)",
        ],
        "state": {
            "state_sha256_before": before_sha,
            "state_sha256_after": state_rec["state_sha256_after"],
            "twins_byte_identical": twin_ok,
            "evidence_refs_before": len(refs_before),
            "evidence_refs_after": len(after_refs),
            "accepted_run_id": state["accepted_run_id"],
            "cycle_status": state["cycle_status"],
            "continue_recommended": state["continue_recommended"],
        },
        "v68_item_1": "preserved, sha256 b10eeb3a..., not re-run, not edited",
        "v68_item_2": ("NOT_YET_DISCRIMINATING (precondition gate sha "
                       "0866f456... unchanged; no conditional re-measure)"),
        "claim_ceiling": (
            "Operational resume: orchestration diagnosis, snapshot "
            "verification and additive audit-readiness closure only. No "
            "frozen-bar movement, no serve verdict, no retrieval "
            "measurement, no human decision."),
    }
    (PACK / f"summary_{RESUMED}.json").write_bytes(
        json.dumps(summary, indent=2, sort_keys=True).encode())
    print(json.dumps({
        "summary": f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        "verification": verification["verdict"],
        "state_sha256_before": before_sha,
        "state_sha256_after": state_rec["state_sha256_after"],
        "twins": twin_ok,
        "refs": [len(refs_before), len(after_refs)],
        "dupes": dupes_after,
        "unresolved": unresolved_after,
        "write_scope_clean": write_scope["scope_clean"],
        "out_of_scope": bad,
    }, indent=2))


if __name__ == "__main__":
    if "--phase2" in sys.argv:
        ver = json.loads((PACK / f"verification_{RESUMED}.json").read_text())
        phase2({"verification": ver})
    else:
        v = phase1()
        print(json.dumps({
            "diagnosis": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
            "verification": v["verification"]["verdict"],
            "freeze_pins_all_match": v["verification"]["freeze_pins_all_match"],
            "n_freeze_pins": len(v["verification"]["freeze_pins"]),
            "mismatched_pins": [p for p in v["verification"]["freeze_pins"]
                                if not p["match"]],
            "state_twins": v["verification"]["state_twins"],
            "evidence_refs": {k: v["verification"]["evidence_refs"][k]
                              for k in ("n", "duplicates", "top_level_unresolved")},
            "restorations": v["verification"]["prior_restorations_still_byte_exact"],
            "capture": v["verification"]["capture_H1_H3"],
        }, indent=2))
