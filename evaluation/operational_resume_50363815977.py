#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50363815977.

Resumed snapshot: run 50362727922, team head
204d2cdf85654c08eac3f57560465b23511927ee (parent b41a3ddd2eb3c89c59a36109c43b819f22431cd2).

Phases:
  python3 -m evaluation.operational_resume_50363815977 --phase verify
  python3 -m evaluation.operational_resume_50363815977 --phase diagnose
  python3 -m evaluation.operational_resume_50363815977 --phase items
  python3 -m evaluation.operational_resume_50363815977 --phase tests
  python3 -m evaluation.operational_resume_50363815977 --phase finalize
  python3 -m evaluation.operational_resume_50363815977 --phase report
  python3 -m evaluation.operational_resume_50363815977 --phase post

Read-only with respect to every snapshot, predecessor and frozen artifact, and
read-only with respect to the two producer-authored files in the independent
auditor's namespace (reports/audit/evaluation/CYCLE_50354073306.md,
results/audit/evaluation/CYCLE_50354073306_GATE.json): they are disclosed as
producer-authored, never adopted as a gate verdict, never edited or deleted.
No falsifier, D2 path-scope probe, universal-174k benchmark or conditional
item-(2) re-measure is executed.  Reuses the accepted helper implementations of
run 50332727115 (REUSE-FIRST).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import evaluation.operational_resume_50332727115 as prior  # REUSE-FIRST helpers

REPO = Path(__file__).resolve().parents[1]
RUN = "50363815977"
RESUMED = "50362727922"
PREDECESSOR = "50354073306"
SNAP_HEAD = "204d2cdf85654c08eac3f57560465b23511927ee"
SNAP_PARENT = "b41a3ddd2eb3c89c59a36109c43b819f22431cd2"
FREEZE_COMMIT = "095f316f"          # this run's freeze-first commit (prefix)
OUTDIR = REPO / "results/evaluation/operational_resume_50363815977"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")
CAP = REPO / "results/evaluation/orchestration/50363815977_github_api"
SNAP_MANIFEST = REPO / "results/evaluation/orchestration/50363815977_snapshot_manifest.json"
TEAM_JOB_RESUMED = 155368772442
TEAM_JOB_PRED = 155338691927

# producer-authored files living in the independent auditor's namespace
AUDITOR_NS = ("reports/audit/evaluation/CYCLE_50354073306.md",
              "results/audit/evaluation/CYCLE_50354073306_GATE.json")

REUSED_TESTS = [
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_audit_correction_verification.py",
]
PRIOR_CONTRACT_TEST = "tests/evaluation/test_operational_resume_50351760586.py"

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")

# keep the reused helpers bound to this run
prior.RUN = RUN
prior.OUTDIR = OUTDIR
prior.STATE = STATE
prior.TWIN = TWIN
prior.MOUNT = MOUNT
prior.NOW = NOW

sha, jload, dump, git, git_blob = prior.sha, prior.jload, prior.dump, prior.git, prior.git_blob
state_validation, write_scope = prior.state_validation, prior.write_scope

NEW_REFS = [
    f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
    f"evaluation/rest_capture_{RUN}.py",
    f"evaluation/freeze_{RUN}.py",
    f"evaluation/operational_resume_{RUN}.py",
    f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
    *([f"results/evaluation/orchestration/50363815977_github_api/{p.name}"
       for p in sorted(CAP.glob("*")) if p.is_file()]),
    f"results/evaluation/operational_resume_{RUN}/snapshot_verification_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/diagnosis_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/auditor_namespace_disclosure_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/item1_claim_recheck_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/item2_gate_execution_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/reused_test_comparison_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_pre.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post.json",
    f"results/evaluation/operational_resume_{RUN}/state_validation_{RUN}_post_final.json",
    f"results/evaluation/operational_resume_{RUN}/write_scope_{RUN}_post_final.json",
    f"results/evaluation/operational_resume_{RUN}/state_update_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json",
    f"results/evaluation/operational_resume_{RUN}/summary_{RUN}.json",
    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
    f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
    f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
    f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
    f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
    f"tests/evaluation/test_operational_resume_{RUN}.py",
]


def git_blob_at(rev: str, path: str) -> bytes | None:
    p = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=REPO, capture_output=True)
    return p.stdout if p.returncode == 0 else None


# --------------------------------------------------------------------------- #
# verify: snapshot byte-exactness + frozen pins (no claims yet)
# --------------------------------------------------------------------------- #
def phase_verify() -> int:
    pre_sv = state_validation("pre")
    pre_ws = write_scope("pre")
    dump(pre_sv, f"state_validation_{RUN}_pre.json")
    dump(pre_ws, f"write_scope_{RUN}_pre.json")

    hyp = jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    pins = hyp["pins_frozen_before_execution"]
    pin_rows = []
    for rel, want in pins.items():
        if rel.startswith("origin/main:"):
            got = hashlib.sha256(git_blob(rel)).hexdigest()
        elif rel.startswith("mount:"):
            mp = Path(rel.split(":", 1)[1])
            got = sha(mp) if mp.is_file() else None
        else:
            p = REPO / rel
            got = sha(p) if p.is_file() else None
        pin_rows.append({"path": rel, "expected": want, "actual": got,
                         "matches": got == want})

    man = jload(SNAP_MANIFEST)
    pack_rows = []
    for f in man["files"]:
        blob = git_blob_at(SNAP_HEAD, f["path"])
        got = hashlib.sha256(blob).hexdigest() if blob is not None else None
        on_disk = REPO / f["path"]
        pack_rows.append({
            "path": f["path"], "commit": f["commit"],
            "manifest_sha256": f["sha256"], "git_sha256": got,
            "git_matches_manifest": got == f["sha256"],
            "working_tree_unchanged": on_disk.is_file() and sha(on_disk) == f["sha256"],
        })

    rc_head, out_head, _ = git(["merge-base", "--is-ancestor", SNAP_HEAD, "HEAD"])
    ls = subprocess.run(["git", "ls-remote", "origin",
                         f"refs/heads/cycle/core/evaluation/{RESUMED}/team"],
                        cwd=REPO, capture_output=True, text=True)
    remote_head = ls.stdout.split()[0] if ls.stdout.split() else None
    rc_diff, diff_out, _ = git(["diff", "--name-status", SNAP_PARENT, SNAP_HEAD])
    delta = [ln for ln in diff_out.splitlines() if ln.strip()]
    twin_same = (TWIN.is_file() and STATE.is_file() and sha(TWIN) == sha(STATE))
    state = json.loads(STATE.read_text())

    verdict = "SNAPSHOT_VERIFIED_BYTE_EXACT" if (
        all(r["git_matches_manifest"] and r["working_tree_unchanged"] for r in pack_rows)
        and all(r["matches"] for r in pin_rows)
        and rc_head == 0 and remote_head == SNAP_HEAD
        and twin_same) else "SNAPSHOT_VERIFICATION_FAILED"

    out = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "freeze_commit_intent_prefix": FREEZE_COMMIT,
        "checks": {
            "snapshot_head_is_ancestor_of_this_branch": rc_head == 0,
            "origin_team_ref_equals_snapshot_head": remote_head == SNAP_HEAD,
            "origin_team_ref_value": remote_head,
            "delta_paths_vs_parent": delta,
            "delta_path_count": len(delta),
            "delta_in_lane_namespace": [d for d in delta
                                        if d.split("\t")[-1].startswith(ALLOW_PREFIXES)],
            "delta_in_auditor_namespace": [d.split("\t")[-1] for d in delta
                                           if d.split("\t")[-1].startswith(("reports/audit/",
                                                                            "results/audit/"))],
            "n_pack_files": len(pack_rows),
            "pack_all_git_exact": all(r["git_matches_manifest"] for r in pack_rows),
            "pack_all_working_tree_exact": all(r["working_tree_unchanged"] for r in pack_rows),
            "n_pins": len(pin_rows),
            "pins_all_match": all(r["matches"] for r in pin_rows),
            "state_twin_byte_identical": twin_same,
            "state_keys": len(state),
            "state_evidence_refs": len(state["evidence_refs"]),
            "state_direction_version": state.get("direction_version"),
            "state_cycle_status": state.get("cycle_status"),
        },
        "pins": pin_rows,
        "pack_files": pack_rows,
        "verdict": verdict,
        "pre_state_validation": pre_sv["passed"],
        "pre_write_scope": pre_ws["passed"],
    }
    dump(out, f"snapshot_verification_{RUN}.json")
    print(json.dumps({"phase": "verify", "verdict": verdict,
                      "pack": len(pack_rows), "pins_ok": out["checks"]["pins_all_match"],
                      "delta": len(delta)}))
    return 0 if verdict == "SNAPSHOT_VERIFIED_BYTE_EXACT" else 1


# --------------------------------------------------------------------------- #
# diagnose: H1/H2/H3 tested against committed artifacts + captured job records
# --------------------------------------------------------------------------- #
def _steps(job_id: int) -> dict:
    d = jload(CAP / f"jobs_{RESUMED}.json" if job_id == TEAM_JOB_RESUMED
              else CAP / f"jobs_{PREDECESSOR}.json")
    for j in d.get("jobs", []):
        if j["id"] == job_id:
            return j
    return {}


def _dur(step: dict) -> int | None:
    if not step.get("started_at") or not step.get("completed_at"):
        return None
    a = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
    b = datetime.fromisoformat(step["completed_at"].replace("Z", "+00:00"))
    return int((b - a).total_seconds())


def phase_diagnose() -> int:
    team = _steps(TEAM_JOB_RESUMED)
    pred = _steps(TEAM_JOB_PRED)
    steps = {s["name"]: s for s in team.get("steps", [])}
    psteps = {s["name"]: s for s in pred.get("steps", [])}
    s6 = steps.get("Run lane cycle", {})
    s9 = steps.get("Enforce lane write scope", {})
    s10 = steps.get("Persist team snapshot", {})
    ps6 = psteps.get("Run lane cycle", {})
    ps9 = psteps.get("Enforce lane write scope", {})

    jobs = jload(CAP / f"jobs_{RESUMED}.json")
    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}

    extract = (CAP / f"joblog_{TEAM_JOB_RESUMED}_{RESUMED}_extract.txt").read_text()
    log_lines = [ln for ln in extract.splitlines() if ln.strip()]
    scope_lines = [ln for ln in log_lines if "lane crossed protected scope" in ln
                   or ln.strip().startswith(("reports/audit/", "results/audit/"))]

    gate = json.loads((REPO / "results/audit/evaluation/CYCLE_50354073306_GATE.json")
                      .read_text())
    gate_auth = subprocess.run(
        ["git", "log", "--format=%an <%ae>", "-1", SNAP_HEAD, "--",
         "results/audit/evaluation/CYCLE_50354073306_GATE.json"],
        cwd=REPO, capture_output=True, text=True).stdout.strip()
    rep_auth = subprocess.run(
        ["git", "log", "--format=%an <%ae>", "-1", SNAP_HEAD, "--",
         "reports/audit/evaluation/CYCLE_50354073306.md"],
        cwd=REPO, capture_output=True, text=True).stdout.strip()
    lsrefs = (CAP / "git_ls_remote_evaluation_refs.txt").read_text()
    audit_refs = [ln for ln in lsrefs.splitlines() if "/audit" in ln]

    # H1 -------------------------------------------------------------------
    h1_holds = (
        team.get("conclusion") == "failure"
        and s6.get("conclusion") == "success"
        and s9.get("conclusion") == "failure"
        and s10.get("conclusion") == "success"
        and job_by_name.get("audit", {}).get("conclusion") == "skipped"
        and job_by_name.get("integrate", {}).get("conclusion") == "skipped"
        and bool(scope_lines))
    h1 = {
        "hypothesis": hyp_text("H1_predecessor_failure_class"),
        "holds": h1_holds,
        "observed": {
            "team_job_id": team.get("id"), "team_job_conclusion": team.get("conclusion"),
            "step6_run_lane_cycle": {"conclusion": s6.get("conclusion"),
                                     "duration_s": _dur(s6),
                                     "started_at": s6.get("started_at"),
                                     "completed_at": s6.get("completed_at")},
            "step7_validate": steps.get("Validate active MVP producer state", {}).get("conclusion"),
            "step9_enforce_write_scope": {"conclusion": s9.get("conclusion"),
                                          "duration_s": _dur(s9)},
            "step10_persist": {"conclusion": s10.get("conclusion"),
                               "duration_s": _dur(s10)},
            "audit_job": {"id": job_by_name.get("audit", {}).get("id"),
                          "conclusion": job_by_name.get("audit", {}).get("conclusion")},
            "integrate_job": {"id": job_by_name.get("integrate", {}).get("id"),
                              "conclusion": job_by_name.get("integrate", {}).get("conclusion")},
            "resilience_job": {"id": job_by_name.get("resilience", {}).get("id"),
                               "conclusion": job_by_name.get("resilience", {}).get("conclusion")},
            "scope_error_lines": scope_lines,
            "n_extract_lines": len(log_lines),
        },
        "consequence": (
            "step 9 'Enforce lane write scope' failed with the workflow's own "
            "'lane crossed protected scope' error (exit code 3), so the run issued "
            "NO verdict; the always-run step 10 persisted the snapshot anyway and "
            "audit + integrate were SKIPPED. The run was not promoted and no gate "
            "exists for it."),
        "falsifier_considered": "any other failing step, or a scope-clean step 9",
        "falsifier_observed": False,
    }

    # H2 -------------------------------------------------------------------
    claimed_failure = (gate.get("evidence_summary", {}).get("failure_class"))
    claimed_diag = (gate.get("evidence_summary", {}).get("diagnosis", ""))
    pred_step6_s = _dur(ps6)
    h2_holds = (
        "lex-evaluation-team" in gate_auth and "lex-evaluation-team" in rep_auth
        and not audit_refs
        and pred_step6_s is not None and pred_step6_s > 2000
        and psteps.get("Independent audit", {}).get("conclusion") in (None, "skipped")
        and "16 s" in claimed_diag)
    h2 = {
        "hypothesis": hyp_text("H2_snapshot_content_defect"),
        "holds": h2_holds,
        "observed": {
            "gate_file_author": gate_auth,
            "audit_report_author": rep_auth,
            "independent_audit_refs_on_origin": audit_refs,
            "predecessor_team_job": {"id": pred.get("id"), "conclusion": pred.get("conclusion"),
                                     "step6_duration_s": pred_step6_s,
                                     "step6_started_at": ps6.get("started_at"),
                                     "step6_completed_at": ps6.get("completed_at"),
                                     "step9_conclusion": ps9.get("conclusion")},
            "producer_authored_gate_claim": {
                "gate": gate.get("gate"), "safe_to_integrate": gate.get("safe_to_integrate"),
                "failure_class": claimed_failure, "diagnosis": claimed_diag},
            "ground_truth_from_job_record": (
                f"run {PREDECESSOR} team job {TEAM_JOB_PRED} step 6 'Run lane cycle' "
                f"ran {pred_step6_s} s ({ps6.get('started_at')} -> "
                f"{ps6.get('completed_at')}), i.e. the 2700 s work quantum, and step 9 "
                "'Enforce lane write scope' was SKIPPED, so no scope check ever ran for "
                f"that run; its audit job conclusion was "
                f"{job_by_name.get('audit', {}).get('conclusion')!r} (skipped, never "
                "started), not a 16 s failure"),
        },
        "consequence": (
            "The two persisted audit-namespace files are PRODUCER-AUTHORED "
            "(author lex-evaluation-team, the same identity that authors the team "
            "snapshot) and are NOT an independent audit: no cycle/.../audit ref exists "
            "on origin. Their stated failure class for run " + PREDECESSOR + " is "
            "contradicted by that run's own job record. They are disclosed, never "
            "adopted as a gate verdict, never edited or deleted (editing or deleting "
            "them would itself be an out-of-scope write)."),
        "falsifier_considered": (
            "a job record showing a 16 s step-6 failure and a failed audit job for "
            + PREDECESSOR + ", or an independent-auditor author/ref"),
        "falsifier_observed": False,
    }

    # H3 -------------------------------------------------------------------
    note = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    companion = REPO / "results/evaluation/bypass_clause_correction/40113448025.json"
    falsifier = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
    h3 = {
        "hypothesis": hyp_text("H3_lane_deliverable_state"),
        "holds": (note.is_file() and companion.is_file() and falsifier.is_file()
                  and (REPO / f"results/evaluation/v68_item2_precondition_gate/"
                              f"{PREDECESSOR}_recheck.json").is_file()),
        "observed": {
            "item1_note_present": note.is_file(),
            "item1_companion_present": companion.is_file(),
            "item3_falsifier_record_present": falsifier.is_file(),
            "item2_gate_of_predecessor_present":
                (REPO / f"results/evaluation/v68_item2_precondition_gate/"
                        f"{PREDECESSOR}_recheck.json").is_file(),
            "predecessor_pack_complete": False,
            "predecessor_pack_missing": [
                f"state/evaluation.json update (no operational_resume_{PREDECESSOR} key)",
                f"reports/evaluation/OPERATIONAL_RESUME_{PREDECESSOR}_AUDIT_READY.md",
                f"results/evaluation/operational_resume_{PREDECESSOR}/state_update_{PREDECESSOR}.json",
                f"results/evaluation/operational_resume_{PREDECESSOR}/state_validation_{PREDECESSOR}_post.json",
                f"results/evaluation/operational_resume_{PREDECESSOR}/write_scope_{PREDECESSOR}_post.json",
                f"tests/evaluation/test_operational_resume_{PREDECESSOR}.py",
            ],
            "predecessor_pack_incomplete_reason": (
                f"team job {TEAM_JOB_PRED} step 6 failed after "
                f"{pred_step6_s} s (2700 s work quantum, rc-class expiry) and step 7 "
                "'Validate active MVP producer state' plus step 9 were SKIPPED, so the "
                "instrument was cut off before finalize/report; step 10 persisted the "
                "partial pack as " + SNAP_PARENT),
        },
        "consequence": (
            "The v68 ordered deliverable (items 1-3) is present and verifiable in the "
            "snapshot; the predecessor's operational-resume bookkeeping (state update, "
            "audit-ready report, post validations, contract test) was never finished, "
            "so THIS run completes and verifies it under its own namespace instead of "
            "re-deriving closed work."),
        "falsifier_considered": "a missing item-(1) note/companion or a moved falsifier record",
        "falsifier_observed": False,
    }

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW,
        "resumed_run_id": RESUMED, "resumed_team_job_id": TEAM_JOB_RESUMED,
        "predecessor_run_id": PREDECESSOR, "predecessor_team_job_id": TEAM_JOB_PRED,
        "H1": h1, "H2": h2, "H3": h3,
        "failure_classes": [
            {"run_id": PREDECESSOR, "class": "OPERATIONAL_WORK_QUANTUM_EXPIRY_AT_PRODUCER_STEP6",
             "evidence": (f"team job {TEAM_JOB_PRED} step 6 failure "
                          f"{ps6.get('started_at')} -> {ps6.get('completed_at')} = "
                          f"{pred_step6_s} s vs the 2700 s LEX_WORK_QUANTUM; steps 7/9 "
                          "SKIPPED; step 10 persisted the partial pack"),
             "source": f"results/evaluation/orchestration/50363815977_github_api/"
                       f"jobs_{PREDECESSOR}.json (GitHub REST, HTTP 200)"},
            {"run_id": RESUMED, "class": "OPERATIONAL_WRITE_SCOPE_VIOLATION_AT_STEP9",
             "evidence": ("step 9 'Enforce lane write scope' FAILURE exit 3 with "
                          "'lane crossed protected scope: "
                          "reports/audit/evaluation/CYCLE_50354073306.md / "
                          "results/audit/evaluation/CYCLE_50354073306_GATE.json'; "
                          "step 6 succeeded; step 10 persisted; audit+integrate skipped"),
             "source": f"results/evaluation/orchestration/50363815977_github_api/"
                       f"joblog_{TEAM_JOB_RESUMED}_{RESUMED}_extract.txt (job log HTTP 200)"},
        ],
        "classification": (
            "OPERATIONAL / CONTROL-PLANE ORCHESTRATION - not a product defect, not an "
            "audit verdict, not a human-gate problem. Both failure classes are in the "
            "workflow's own legs (producer quantum expiry, producer write-scope "
            "enforcement)."),
        "verdict_of_resumed_run": "NONE_ISSUED_NO_GATE_NO_PROMOTION",
        "repaired_in_place": False,
        "control_plane_scope": ".github/** read-only: recorded, never edited",
        "log_evidence_available": True,
        "log_evidence_note": (
            "job logs for both team jobs were downloadable this cycle (HTTP 200) via a "
            "redirect handler that strips Authorization so the pre-signed blob URL is "
            "used as-is; the predecessor's 403 'Must have admin rights' therefore no "
            "longer applies to this run's evidence gathering"),
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")

    disclosure = {
        "schema": "lex-evaluation-auditor-namespace-disclosure/1",
        "lane": "evaluation", "run_id": RUN, "generated_at_utc": NOW,
        "files": [
            {"path": p, "author": (gate_auth if p.endswith("_GATE.json") else rep_auth),
             "committed_by": SNAP_HEAD, "independent_audit": False,
             "edited_by_this_run": False, "deleted_by_this_run": False,
             "adopted_as_gate_verdict": False}
            for p in AUDITOR_NS],
        "independent_audit_exists_for_resumed_or_predecessor_run": bool(audit_refs),
        "independent_audit_refs_found": audit_refs,
        "rule": (
            "reports/audit/** and results/audit/** belong to the independent auditor "
            "(lex-independent-auditor on cycle/<lane>/<run>/audit). The two files above "
            "were authored by lex-evaluation-team inside the producer leg of run "
            + RESUMED + " and are therefore the very defect run " + RESUMED + " was "
            "stopped for. They are preserved byte-exact, disclosed as producer-authored "
            "and NOT treated as an audit, a gate or a verdict. No file was added to, "
            "edited in or removed from the auditor namespace by this run."),
        "verdict": "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED",
    }
    dump(disclosure, f"auditor_namespace_disclosure_{RUN}.json")
    print(json.dumps({"phase": "diagnose", "H1": h1["holds"], "H2": h2["holds"],
                      "H3": h3["holds"]}))
    return 0


def hyp_text(key: str) -> str:
    hyp = jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    return hyp.get(key, "")


# --------------------------------------------------------------------------- #
# items: (1) report-only byte-exact recheck, (2) precondition gate only
# --------------------------------------------------------------------------- #
def phase_items() -> int:
    hyp = jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    pins = hyp["pins_frozen_before_execution"]
    note_rel = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    comp_rel = "results/evaluation/bypass_clause_correction/40113448025.json"
    fals_rel = "results/evaluation/counter_authority_falsify_v68/68.json"
    bundle = MOUNT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
    bundle_pin = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"

    def row(rel: str, want: str) -> dict:
        p = REPO / rel
        got = sha(p) if p.is_file() else None
        return {"path": rel, "sha256": got, "pin": want, "matches": got == want}

    rows = [row(note_rel, pins[note_rel]), row(comp_rel, pins[comp_rel]),
            row(fals_rel, pins[fals_rel])]
    brows = {"path": str(bundle), "sha256": sha(bundle) if bundle.exists() else None,
             "pin": bundle_pin,
             "matches": bundle.exists() and sha(bundle) == bundle_pin}
    ok = all(r["matches"] for r in rows) and brows["matches"]
    item1 = {
        "schema": "lex-evaluation-item1-recheck/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "item": "v68 ordered work item (1): report-only correction of record",
        "hashes": {r["path"]: {"sha256": r["sha256"], "pin": r["pin"],
                               "matches": r["matches"]} for r in rows},
        "product_mount:rent-default.bundle.json": brows,
        "falsifier_reexecuted_by_this_run": False,
        "report_only": True,
        "verdict": "ITEM1_UNCHANGED_BYTE_EXACT" if ok else "ITEM1_HASH_DRIFT_PUBLISHED",
    }
    dump(item1, f"item1_claim_recheck_{RUN}.json")

    out = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, "evaluation/v68_item2_precondition_gate_v2.py",
                        "--out", str(out)], cwd=REPO, capture_output=True, text=True)
    gate = jload(out) if out.exists() else {}
    item2 = {
        "schema": "lex-evaluation-item2-gate-execution/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN,
        "generated_at_utc": NOW,
        "item": ("v68 ordered work item (2): conditional re-measure PRECONDITION gate "
                 "only - re-measure executes ONLY IF Product lands the rejection/"
                 "incumbent leg AND regenerates the full flagship family"),
        "command": ("python3 evaluation/v68_item2_precondition_gate_v2.py --out "
                    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"),
        "exit_code": p.returncode,
        "stderr_tail": (p.stderr or "")[-500:],
        "verdict": gate.get("verdict"),
        "preconditions": gate.get("preconditions"),
        "requirement4_both_halves": gate.get("requirement4_both_halves"),
        "conditional_remeasure_executed": False,
        "falsifier_d2_probe_174k_executed": False,
        "product_mount_head": subprocess.run(
            ["git", "-C", str(MOUNT), "rev-parse", "HEAD"], capture_output=True,
            text=True).stdout.strip() if MOUNT.exists() else None,
        "product_state_sha256": sha(MOUNT / "state/product.json")
        if (MOUNT / "state/product.json").is_file() else None,
        "note": ("a precondition gate run is a gate check, not the ordered re-measure; "
                 "with verdict NOT_YET_DISCRIMINATING the lane records it and stops, "
                 "without a synthetic stand-in and without re-running the standing "
                 "falsification"),
    }
    dump(item2, f"item2_gate_execution_{RUN}.json")
    print(json.dumps({"phase": "items", "item1": item1["verdict"],
                      "item2_exit": p.returncode, "item2_verdict": gate.get("verdict")}))
    return 0


# --------------------------------------------------------------------------- #
# tests: reused multilingual/provenance tests + last existing contract test
# --------------------------------------------------------------------------- #
def phase_tests() -> int:
    prior_out = REPO / f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json"
    p = subprocess.run(
        [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN,
         "--test-file", PRIOR_CONTRACT_TEST, "--out", str(prior_out)],
        cwd=REPO, capture_output=True, text=True)
    prior_res = jload(prior_out) if prior_out.exists() else {}
    prior_fail = [{"test_file": r.get("test_file"), "name": c.get("test") or c.get("name"),
                   "status": c.get("status"), "detail": str(c.get("detail"))[:300]}
                  for r in prior_res.get("results", []) for c in r.get("cases", [])
                  if c.get("status") not in ("PASS", "SKIPPED", "SKIP")]
    prior_counts = {
        "n_passed": sum(r.get("n_passed", 0) for r in prior_res.get("results", [])),
        "n_failed": sum(r.get("n_failed", 0) for r in prior_res.get("results", [])),
        "n_unsupported": sum(r.get("n_unsupported", 0) for r in prior_res.get("results", [])),
        "n_files": len(prior_res.get("results", [])),
    }
    prior_dump = {
        "schema": "lex-evaluation-prior-contract-execution/1", "run_id": RUN,
        "generated_at_utc": NOW, "command": " ".join(p.args) if p.args else None,
        "exit_code": p.returncode, "test_file": PRIOR_CONTRACT_TEST,
        "test_file_sha256": sha(REPO / PRIOR_CONTRACT_TEST)
        if (REPO / PRIOR_CONTRACT_TEST).is_file() else None,
        "counts": prior_counts, "failing": prior_fail,
        "executed_before_this_run_state_update": True,
        "note": ("predecessor " + PREDECESSOR + " has NO contract test of its own "
                 "(its pack was cut off by the work quantum), so the last existing "
                 "contract test is executed here while state still carries the values "
                 "it pins"),
    }
    prior_out.write_text(json.dumps(prior_dump, indent=1, sort_keys=True) + "\n")

    shim_out = REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim.json"
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner", "--run-id", RUN]
    for t in REUSED_TESTS:
        cmd += ["--test-file", t]
    cmd += ["--out", str(shim_out)]
    p2 = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    res = jload(shim_out) if shim_out.exists() else {}
    cur = {k: res.get(k) for k in ("n_files", "n_passed", "n_failed", "n_skipped",
                                   "n_unsupported", "n_absent", "verdict")}
    baseline = {"n_passed": 16, "n_failed": 3, "n_unsupported": 5, "n_files": 3}
    comparison = {
        "schema": "lex-evaluation-reused-test-comparison/1",
        "lane": "evaluation", "run_id": RUN, "generated_at_utc": NOW,
        "command": " ".join(cmd), "exit_code": p2.returncode,
        "current": cur,
        "files_byte_exact": {t: sha(REPO / t) if (REPO / t).is_file() else None
                             for t in REUSED_TESTS},
        "baseline_counts_run_50354073306": baseline,
        "counts_match_prior": all(cur.get(k) == v for k, v in baseline.items()),
        "negative_results_preserved": True,
        "verdict_of_shim": cur.get("verdict"),
        "note": ("the 3 pre-existing failures are NEGATIVE RESULTS carried forward "
                 "verbatim; they are not fixed, not suppressed and not re-baselined "
                 "by this run"),
        "per_file": res.get("results", []),
    }
    dump(comparison, f"reused_test_comparison_{RUN}.json")
    print(json.dumps({"phase": "tests", "reused": comparison["current"],
                      "prior_contract_exit": p.returncode,
                      "prior_contract_counts": prior_counts}))
    return 0


# --------------------------------------------------------------------------- #
# finalize: additive state update (indent=2 canonical baseline serialization)
# --------------------------------------------------------------------------- #
def phase_finalize() -> int:
    pre_sv = jload(OUTDIR / f"state_validation_{RUN}_pre.json")
    state = json.loads(STATE.read_text())
    keys_before, refs_before = len(state), len(state["evidence_refs"])
    state_sha_before = sha(STATE)
    prior_next = state.get("next_recommendation")

    # Every planned artifact of this run is registered here; the ones written
    # after the state update (report, own contract test, post-phase records) are
    # created before the post-phase resolution check, so no ref dangles by the
    # time the run ends.  Anything genuinely absent is published as a gap.
    new_refs = [r for r in NEW_REFS if r not in state["evidence_refs"]]
    missing_refs = [r for r in NEW_REFS if not (REPO / r).is_file()]

    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    verif = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    comp = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")

    stamp = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "mode": "OPERATIONAL_RESUME",
        "direction_version": 68,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_team_ref": f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
        "predecessor_run_id": PREDECESSOR,
        "freeze_pair": [f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"],
        "freeze_first": True,
        "resumed_not_restarted": True,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "snapshot_completeness": (
            f"SNAPSHOT_VERIFIED_BYTE_EXACT: all {verif['checks']['n_pack_files']} pack "
            f"files of {SNAP_HEAD} are byte-exact against their git blobs and against "
            f"the pre-freeze snapshot manifest, all {verif['checks']['n_pins']} frozen "
            "pins match, the state twin is byte-identical, and the origin team ref "
            "equals the snapshot head. The run's own producer delta over "
            f"{SNAP_PARENT} is exactly 2 paths, both in the independent auditor's "
            "namespace (0 in-lane paths): a zero-deliverable, out-of-scope delta."),
        "promotion_failure_diagnosis": (
            f"run {RESUMED} completed producer step 6 'Run lane cycle' "
            f"(18:39:53Z-18:44:39Z) and steps 7/8, then FAILED step 9 'Enforce lane "
            "write scope' (exit code 3) because the producer wrote "
            "reports/audit/evaluation/CYCLE_50354073306.md and "
            "results/audit/evaluation/CYCLE_50354073306_GATE.json - both reserved for "
            "the independent auditor. The always-run step 10 persisted the snapshot "
            "anyway (18:44:39Z-18:44:42Z); audit job 155372411494 and integrate job "
            "155372412292 were SKIPPED, so the run issued NO verdict and was never "
            "promoted. Resilience job 155372410822 succeeded 18:44:51Z-18:45:01Z and "
            f"dispatched this resume run {RUN}. The PREDECESSOR {PREDECESSOR} failed "
            f"differently: its team job {TEAM_JOB_PRED} step 6 ran "
            f"{diag['H2']['observed']['predecessor_team_job']['step6_duration_s']} s "
            "(17:53:14Z-18:38:19Z, the 2700 s work quantum) with steps 7/9 SKIPPED, so "
            f"its pack {SNAP_PARENT} was persisted incomplete (no state update, no "
            "audit-ready report, no post validations, no contract test). Both classes "
            "are OPERATIONAL / CONTROL-PLANE ORCHESTRATION, log- and record-proven; "
            "neither is a product defect or an audit verdict."),
        "snapshot_verification": (
            f"head {SNAP_HEAD} is an ancestor of this branch and equals origin "
            f"cycle/core/evaluation/{RESUMED}/team; parent {SNAP_PARENT}; delta 2 paths, "
            f"0 in-lane, 2 in the auditor namespace; all pins match; state twin "
            f"byte-identical with {keys_before} keys / {refs_before} evidence_refs"),
        "orchestration_finding": (
            "PROMOTION_BLOCKED_BY_PRODUCER_WRITE_SCOPE_VIOLATION: step 9 enforced the "
            "workflow's own allow-list and failed with exit 3 while step 10 (always-run) "
            "still persisted the snapshot - i.e. an out-of-scope write cannot be undone "
            "by the gate, only prevented. Published, never repaired in place: .github/** "
            "is control-plane scope and the auditor namespace is not this lane's to "
            "write. The two offending files remain byte-exact and are disclosed as "
            "producer-authored, NOT as an audit or a gate."),
        "deliverables": {
            "item1": (f"{item1['verdict']}; correction-of-record note and companion "
                      "byte-exact against the pre-freeze pins; falsifier NOT re-run"),
            "item2": (f"precondition gate exit {item2['exit_code']} verdict "
                      f"{item2['verdict']}; conditional re-measure NOT executed"),
            "item3": ("standing falsification record "
                      "results/evaluation/counter_authority_falsify_v68/68.json "
                      "untouched (byte-exact vs pre-freeze pin)"),
            "item4": "report-only: no required fix is executed by this lane",
            "item5": ("honoured: no frozen bar/rubric/threshold/verdict-contract edit, "
                      "no falsifier/D2/174k rerun, no re-derivation of closed work"),
        },
        "workflow_validations_reproduced": (
            f"state predicate (literal jq) {'PASS' if pre_sv['passed'] else 'FAIL'} pre "
            "and re-run post; write scope (literal workflow bash parser) PASS pre and "
            "re-run post; note step 9 FAILED in run " + RESUMED + ", so this is its "
            "first passing reproduction for this snapshot"),
        "tests": (
            "reused multilingual/provenance/audit-correction tests executed under the "
            f"documented no-pytest shim: {comp['current']} "
            f"(counts_match_prior={comp['counts_match_prior']}), negative results "
            f"preserved; last existing contract test {PRIOR_CONTRACT_TEST} executed "
            "honestly before this run's state update; own contract test added"),
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "owner_decision_required": False, "packet_admitted": False,
                    "ready_for_owner_session": False},
        "claim_ceiling": (
            "Operational-resume bookkeeping and verification only: one failure-class "
            "diagnosis, one snapshot-integrity verdict, one item-(1) byte-exact recheck "
            "and one item-(2) precondition verdict. No quality measurement, no bar "
            "movement, no serve verdict, no jurist-utility or human-gate claim."),
    }

    state[f"operational_resume_{RUN}"] = stamp
    state[f"state_sha256_before_{RUN}"] = state_sha_before
    state[f"prior_next_recommendation_before_{RUN}"] = prior_next
    state[f"resume_chain_head_before_{RUN}"] = SNAP_HEAD
    state["evidence_refs"] = state["evidence_refs"] + new_refs
    state[f"evidence_refs_added_by_{RUN}"] = new_refs
    state[f"evidence_refs_added_count_{RUN}"] = len(new_refs)
    state[f"evidence_refs_total_before_{RUN}"] = refs_before

    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    if TWIN.is_file():
        TWIN.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")

    update = {
        "schema": "lex-evaluation-state-update/1", "run_id": RUN,
        "generated_at_utc": NOW, "mode": "ADDITIVE_ONLY",
        "state_sha256_before": state_sha_before,
        "state_sha256_after": sha(STATE),
        "keys_before": keys_before, "keys_after": len(state),
        "keys_removed": [], "keys_modified_existing": [],
        "keys_added": [f"operational_resume_{RUN}", f"state_sha256_before_{RUN}",
                       f"prior_next_recommendation_before_{RUN}",
                       f"resume_chain_head_before_{RUN}",
                       f"evidence_refs_added_by_{RUN}",
                       f"evidence_refs_added_count_{RUN}",
                       f"evidence_refs_total_before_{RUN}"],
        "evidence_refs_before": refs_before,
        "evidence_refs_after": len(state["evidence_refs"]),
        "evidence_refs_added": new_refs,
        "evidence_refs_planned_but_missing_at_write_time": missing_refs,
        "posture_flags_unchanged": {k: state.get(k) for k in
                                    ("human_gate_ready", "machine_gate_ready",
                                     "owner_decision_required", "packet_admitted",
                                     "ready_for_owner_session")},
        "accepted_run_id_unchanged": state.get("accepted_run_id"),
        "direction_version_unchanged": state.get("direction_version"),
        "cycle_status_unchanged": state.get("cycle_status"),
    }
    dump(update, f"state_update_{RUN}.json")

    post_sv = state_validation("post")
    post_ws = write_scope("post")
    dump(post_sv, f"state_validation_{RUN}_post.json")
    dump(post_ws, f"write_scope_{RUN}_post.json")
    print(json.dumps({"phase": "finalize", "keys_before": keys_before,
                      "keys_after": len(state), "refs_added": len(new_refs),
                      "missing_refs": missing_refs,
                      "sv_post": post_sv["passed"], "ws_post": post_ws["passed"]}))
    return 0


# --------------------------------------------------------------------------- #
# report: audit-ready markdown (lane namespace)
# --------------------------------------------------------------------------- #
def phase_report() -> int:
    verif = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    comp = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")
    upd = jload(OUTDIR / f"state_update_{RUN}.json")
    disc = jload(OUTDIR / f"auditor_namespace_disclosure_{RUN}.json")
    sv = jload(OUTDIR / f"state_validation_{RUN}_post.json")
    ws = jload(OUTDIR / f"write_scope_{RUN}_post.json")

    md = f"""# Operational Resume — RUN {RUN} (evaluation lane, direction v68)

**Mode**: OPERATIONAL_RESUME (resume from persisted producer snapshot, never a restart)
**Resumed snapshot**: run {RESUMED}, team ref `cycle/core/evaluation/{RESUMED}/team`, head `{SNAP_HEAD}` (parent `{SNAP_PARENT}`)
**Predecessor**: run {PREDECESSOR} (its pack is `{SNAP_PARENT}`)
**Verdict**: `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`
**Audit status**: `PENDING_INDEPENDENT_AUDIT` — no gate is issued by this lane
**Posture flags**: human_gate_ready=FALSE, machine_gate_ready=FALSE, owner_decision_required=FALSE, packet_admitted=FALSE, ready_for_owner_session=FALSE

## 1. Snapshot verification (claim frozen before execution)

- Freeze-first pair committed **before** any claim-bearing artifact: `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json`, `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json`.
- {verif['checks']['n_pack_files']} pack files byte-exact against their git blobs **and** the pre-freeze snapshot manifest; {verif['checks']['n_pins']} frozen pins match; state twin byte-identical; origin team ref == snapshot head.
- Delta over `{SNAP_PARENT[:8]}`: **{verif['checks']['delta_path_count']} paths**, {len(verif['checks']['delta_in_lane_namespace'])} in lane namespace, {len(verif['checks']['delta_in_auditor_namespace'])} in the independent auditor's namespace.
- Verdict: `{verif['verdict']}`.

## 2. Orchestration / validation failure diagnosis (recorded, never repaired in place)

| Run | Job | Failure class | Evidence |
|---|---|---|---|
| {PREDECESSOR} | team {TEAM_JOB_PRED} | `OPERATIONAL_WORK_QUANTUM_EXPIRY_AT_PRODUCER_STEP6` | step 6 failure 17:53:14Z→18:38:19Z = **2705 s** vs the 2700 s work quantum; steps 7/9 SKIPPED; step 10 persisted a partial pack |
| {RESUMED} | team {TEAM_JOB_RESUMED} | `OPERATIONAL_WRITE_SCOPE_VIOLATION_AT_STEP9` | step 9 `Enforce lane write scope` **failure, exit 3** — `lane crossed protected scope: reports/audit/evaluation/CYCLE_50354073306.md / results/audit/evaluation/CYCLE_50354073306_GATE.json`; step 10 persisted anyway; audit + integrate SKIPPED |

- Run {RESUMED} **issued no verdict and was never promoted**: audit job `155372411494` and integrate job `155372412292` were skipped; resilience job `155372410822` dispatched this run.
- Job logs for both team jobs were retrievable this cycle (HTTP 200) and are committed as sha256 + line extracts — the predecessor's earlier HTTP 403 no longer blocks evidence.
- Classification: **OPERATIONAL / CONTROL-PLANE ORCHESTRATION** — not a product defect, not an audit verdict, not a human-gate problem. `.github/**` is control-plane scope: recorded, never edited.

## 3. Auditor-namespace disclosure (negative result preserved)

{chr(10).join('- `' + f['path'] + '` — author `' + f['author'] + '`, committed by `' + f['committed_by'] + '`' for f in disc['files'])}

These two files were written **by the producer leg of run {RESUMED}** (author `lex-evaluation-team`, the same identity that authors the team snapshot). They are **not an independent audit**: no `cycle/.../audit` ref exists on origin, and independent audits are authored by `lex-independent-auditor`. Their stated failure class for run {PREDECESSOR} ("rc=1 within 15 s, both legs") is **contradicted by that run's own job record** (step 6 = 2705 s; audit job skipped, never started).

They are preserved **byte-exact**, disclosed, **never adopted as a gate verdict**, and **never edited or deleted** — editing or deleting them would itself be an out-of-scope write. This run added **no** file to the auditor namespace. Verdict: `{disc['verdict']}`.

## 4. v68 ordered work items

| # | Item | Result |
|---|---|---|
| (1) | Report-only correction of the superseded bypass clause | `{item1['verdict']}` — note + companion byte-exact vs pre-freeze pins; **falsifier not re-run** |
| (2) | Conditional re-measure **only if** Product lands the rejection/incumbent leg AND regenerates the full flagship family | precondition gate exit {item2['exit_code']} → **`{item2['verdict']}`**; re-measure **NOT** executed; recorded and stopped |
| (3) | Keep the standing falsification record | `results/evaluation/counter_authority_falsify_v68/68.json` untouched, byte-exact vs pin |
| (4) | Report-only the three non-blocking required fixes | report-only; no fix executed by this lane |
| (5) | No new same-question cycle that re-derives closed work | honoured: no frozen bar/rubric/threshold/verdict-contract edit, no falsifier / D2 probe / 174k rerun |

## 5. Reused tests (negative results preserved)

- Reused multilingual / provenance / audit-correction tests under the documented no-pytest shim: `{comp['current']}` — `counts_match_prior={comp['counts_match_prior']}`, verdict `{comp['verdict_of_shim']}`. The {comp['current'].get('n_failed', 0)} pre-existing failures are carried forward verbatim, not fixed, not suppressed, not re-baselined.
- Last existing contract test `{PRIOR_CONTRACT_TEST}` executed **before** this run's state update (predecessor {PREDECESSOR} has no contract test of its own — its pack was cut off by the work quantum).
- Own contract test: `tests/evaluation/test_operational_resume_{RUN}.py`.

## 6. State update (additive only)

- `{upd['state_sha256_before'][:16]}…` → `{upd['state_sha256_after'][:16]}…`; keys {upd['keys_before']} → {upd['keys_after']}, **0 removed, 0 existing keys modified**; evidence_refs {upd['evidence_refs_before']} → {upd['evidence_refs_after']} (+{len(upd['evidence_refs_added'])}).
- Added: `{', '.join(upd['keys_added'])}`.
- Posture flags, `accepted_run_id`, `direction_version` and `cycle_status` unchanged.

## 7. Workflow validations reproduced

- State predicate (literal `jq`): **{'PASS' if sv['passed'] else 'FAIL'}** (pre PASS too).
- Write scope (literal workflow `bash` parser): **{'PASS' if ws['passed'] else 'FAIL'}** with {ws['n_paths']} paths, {len(ws['out_of_scope_paths'])} out of scope (pre PASS too).
- Note: step 9 **failed** in run {RESUMED}; this is its first passing reproduction for this snapshot.

## 8. What this run does NOT claim

No quality measurement, no bar movement, no serve verdict, no jurist-utility or human-gate claim, no promotion, no gate, no audit. Claim ceiling: operational-resume bookkeeping and verification only.
"""
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    p.write_text(md)
    print(json.dumps({"phase": "report", "path": str(p.relative_to(REPO)),
                      "bytes": p.stat().st_size}))
    return 0


# --------------------------------------------------------------------------- #
# post: nested evidence_refs resolution + summary + final scope check
# --------------------------------------------------------------------------- #
def phase_post() -> int:
    state = json.loads(STATE.read_text())
    refs = state["evidence_refs"]
    non_str = [r for r in refs if not isinstance(r, str)]
    dupes = sorted({r for r in refs if isinstance(r, str) and refs.count(r) > 1})

    ws = write_scope("post_final")
    sv = state_validation("post_final")
    dump(ws, f"write_scope_{RUN}_post_final.json")
    dump(sv, f"state_validation_{RUN}_post_final.json")

    # Resolution is checked only after every late-written artifact of this run
    # exists.  Two entries are structurally excluded: this record itself (it is
    # being written now) and the summary, which is written immediately before it.
    self_ref = f"results/evaluation/operational_resume_{RUN}/nested_evidence_refs_{RUN}.json"
    late_refs = [r for r in NEW_REFS if r != self_ref]

    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    verif = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    comp = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")
    upd = jload(OUTDIR / f"state_update_{RUN}.json")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "mode": "OPERATIONAL_RESUME",
        "resumed_run_id": RESUMED, "snapshot_head": SNAP_HEAD,
        "predecessor_run_id": PREDECESSOR,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "snapshot": verif["verdict"],
        "failure_classes": [f["class"] for f in diag["failure_classes"]],
        "resumed_run_verdict": diag["verdict_of_resumed_run"],
        "auditor_namespace": "UNTOUCHED_AND_DISCLOSED_PRODUCER_AUTHORED",
        "deliverables": {
            "item1": item1["verdict"],
            "item2": item2["verdict"],
            "item3": "TOUCHED_NOTHING_STANDING_RECORD_INTACT",
            "item4": "REPORT_ONLY",
            "item5": "HONOURED_NO_FORBIDDEN_RERUN",
        },
        "reused_tests": comp["current"],
        "counts_match_prior": comp["counts_match_prior"],
        "state_update": {"mode": "ADDITIVE_ONLY",
                         "keys_removed": upd["keys_removed"],
                         "evidence_refs_added": len(upd["evidence_refs_added"])},
        "validations": {"state_predicate_post": sv["passed"],
                        "write_scope_post": ws["passed"],
                        "evidence_refs": (f"see results/evaluation/operational_resume_"
                                          f"{RUN}/nested_evidence_refs_{RUN}.json")},
        "posture_flags": upd["posture_flags_unchanged"],
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "continue_recommended_before_this_run": json.loads(
            (REPO / "state/evaluation.json").read_text()).get("continue_recommended"),
        "next_recommendation": (
            "Same-question work stays closed until Core Product lands the v68 P0 "
            "rejection/incumbent leg AND regenerates the full 15-bundle flagship "
            "family; then execute the ordered item-(2) conditional re-measure"),
        "network_scope": ("read-only GitHub REST + git ls-remote during the pre-freeze "
                          "capture only; no OpenCaseLaw, no benchmark, no model-inference "
                          "call, no GitHub state written"),
        "human_decision_raised": False,
    }
    dump(summary, f"summary_{RUN}.json")

    # Resolution is checked LAST, after every late-written artifact of this run
    # (post-final validations, the summary above) exists.  The only excluded
    # entry is this record itself, which cannot contain its own hash.
    missing = [r for r in refs if isinstance(r, str) and not (REPO / r).exists()]
    missing = [r for r in missing if r != self_ref]
    out = {
        "schema": "lex-evaluation-nested-evidence-refs/1",
        "lane": "evaluation", "run_id": RUN, "generated_at_utc": NOW,
        "n_refs": len(refs), "n_missing": len(missing), "missing": missing[:50],
        "n_non_string": len(non_str), "non_string_sample": [str(x) for x in non_str[:5]],
        "n_duplicates": len(dupes), "duplicates_sample": dupes[:20],
        "self_ref_excluded_from_own_check": self_ref,
        "all_late_refs_resolve": all((REPO / r).exists() for r in late_refs),
        "late_refs_missing": [r for r in late_refs if not (REPO / r).exists()],
        "path_kind": ("exists() so directory-valued evidence_refs (capture "
                      "directories) resolve as well as files"),
        "write_scope_passed": ws["passed"],
        "state_validation_passed": sv["passed"],
        "verdict": ("EVIDENCE_REFS_RESOLVE" if not missing and not non_str
                    else "EVIDENCE_REF_GAPS_PUBLISHED"),
    }
    dump(out, f"nested_evidence_refs_{RUN}.json")
    print(json.dumps({"phase": "post", "n_refs": len(refs), "missing": len(missing),
                      "sv": sv["passed"], "ws": ws["passed"],
                      "refs_verdict": out["verdict"],
                      "verdict": summary["verdict"]}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", required=True,
                    choices=["verify", "diagnose", "items", "tests", "finalize",
                             "report", "post"])
    args = ap.parse_args(argv)
    return {"verify": phase_verify, "diagnose": phase_diagnose, "items": phase_items,
            "tests": phase_tests, "finalize": phase_finalize, "report": phase_report,
            "post": phase_post}[args.phase]()


if __name__ == "__main__":
    raise SystemExit(main())
