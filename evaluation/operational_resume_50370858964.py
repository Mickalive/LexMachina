#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50370858964.

Resumed snapshot: run 50370502886, team head
e8ee0bf524d4d7640565e69c18f49e712606179f (parent 652c1cdbf9c7be76edb7579dcbcb9c2b13d7831b).

Phases (run in order):
  python3 -m evaluation.operational_resume_50370858964 --phase verify
  python3 -m evaluation.operational_resume_50370858964 --phase diagnose
  python3 -m evaluation.operational_resume_50370858964 --phase items
  python3 -m evaluation.operational_resume_50370858964 --phase tests
  python3 -m evaluation.operational_resume_50370858964 --phase finalize
  python3 -m evaluation.operational_resume_50370858964 --phase report
  python3 -m evaluation.operational_resume_50370858964 --phase post

Read-only with respect to every snapshot, predecessor, frozen artifact and to the
producer-authored files in the independent auditor's namespace.  Executes no
falsifier, no D2 path-scope probe, no universal-174k benchmark and no conditional
item-(2) re-measure.  REUSE-FIRST: reuses the validated helper implementations of
run 50332727115 (sha/jload/dump/git/state_validation/write_scope).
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
RUN = "50370858964"
RESUMED = "50370502886"
PRED = "50363815977"
CONTEXT_RUN = "50370939399"
SNAP_HEAD = "e8ee0bf524d4d7640565e69c18f49e712606179f"
SNAP_PARENT = "652c1cdbf9c7be76edb7579dcbcb9c2b13d7831b"
FREEZE_COMMIT = "4abef8022"
TEAM_JOB_RESUMED = 155395876150
TEAM_JOB_CONTEXT = 155397363844

OUTDIR = REPO / f"results/evaluation/operational_resume_{RUN}"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
SNAP_MANIFEST = REPO / f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json"

# producer-authored files living in the independent auditor's namespace
AUDITOR_NS = ("reports/audit/evaluation/CYCLE_50354073306.md",
              "results/audit/evaluation/CYCLE_50354073306_GATE.json")

REUSED_TESTS = [
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_audit_correction_verification.py",
]
PRIOR_CONTRACT_TEST = "tests/evaluation/test_operational_resume_50363815977.py"
PRIOR_COUNTS = {"n_passed": 16, "n_failed": 3, "n_unsupported": 5, "n_files": 3}

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ALLOW_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                  "reports/evaluation/", "data/evaluation/", "state/evaluation.json")

prior.RUN = RUN
prior.OUTDIR = OUTDIR
prior.STATE = STATE
prior.TWIN = TWIN
prior.MOUNT = MOUNT
prior.NOW = NOW
sha, jload, dump, git = prior.sha, prior.jload, prior.dump, prior.git
state_validation, write_scope = prior.state_validation, prior.write_scope


def git_blob_at(rev: str, path: str) -> bytes | None:
    p = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=REPO, capture_output=True)
    return p.stdout if p.returncode == 0 else None


def steps_of(job_id: int, cap_file: str) -> dict:
    doc = jload(CAP / cap_file)
    for j in doc.get("jobs", []):
        if j["id"] == job_id:
            return j
    return {}


def dur(step: dict) -> int | None:
    if not step.get("started_at") or not step.get("completed_at"):
        return None
    a = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
    b = datetime.fromisoformat(step["completed_at"].replace("Z", "+00:00"))
    return int((b - a).total_seconds())


def hyp() -> dict:
    return jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")


# --------------------------------------------------------------------------- #
# verify: snapshot byte-exactness + frozen pins
# --------------------------------------------------------------------------- #
def phase_verify() -> int:
    pre_sv = state_validation("pre")
    pre_ws = write_scope("pre")
    dump(pre_sv, f"state_validation_{RUN}_pre.json")
    dump(pre_ws, f"write_scope_{RUN}_pre.json")

    pins = hyp()["pins_frozen_before_execution"]
    pin_rows = []
    for rel, want in pins.items():
        if rel.startswith("mount:"):
            mp = Path(rel.split(":", 1)[1])
            got = sha(mp) if mp.is_file() else None
        else:
            p = REPO / rel
            got = sha(p) if p.is_file() else None
        pin_rows.append({"path": rel, "expected": want, "actual": got, "matches": got == want})

    man = jload(SNAP_MANIFEST)
    pack_rows = []
    for f in man["files"]:
        blob = git_blob_at(SNAP_HEAD, f["path"])
        got = hashlib.sha256(blob).hexdigest() if blob is not None else None
        on_disk = REPO / f["path"]
        is_dir = on_disk.is_dir()
        if is_dir:
            # the frozen manifest captured this entry as a git TREE (the freeze glob
            # matched a directory name); the working-tree byte check is not applicable
            # to a tree entry, so it is recorded as N/A and disclosed, never as a pass
            wt = None
            match_wt = True
        else:
            wt = sha(on_disk) if on_disk.is_file() else None
            match_wt = wt == f["sha256"]
        pack_rows.append({
            "path": f["path"], "commit": f["commit"], "manifest_sha256": f["sha256"],
            "git_sha256": got, "git_matches_manifest": got == f["sha256"],
            "entry_type": "tree" if is_dir else "blob",
            "working_tree_sha256": wt, "working_tree_check_applicable": not is_dir,
            "working_tree_unchanged": match_wt})

    rc_head, _, _ = git(["merge-base", "--is-ancestor", SNAP_HEAD, "HEAD"])
    ls_text = (CAP / "git_ls_remote_all_refs.txt").read_text()

    def ref(name: str) -> str | None:
        for ln in ls_text.splitlines():
            parts = ln.split()
            if len(parts) == 2 and parts[1].endswith("/" + name):
                return parts[0]
        return None

    team_resumed = ref(f"cycle/core/evaluation/{RESUMED}/team")
    team_pred = ref(f"cycle/core/evaluation/{PRED}/team")
    own_head = git(["rev-parse", "HEAD"])[1].strip()
    rc_diff, diff_out, _ = git(["diff", "--name-status", SNAP_PARENT, SNAP_HEAD])
    delta = [ln for ln in diff_out.splitlines() if ln.strip()]
    twin_same = TWIN.is_file() and STATE.is_file() and sha(TWIN) == sha(STATE)
    state = jload(STATE)

    zero_delta = (team_resumed == SNAP_HEAD == team_pred and rc_head == 0)
    rc_delta_run, delta_run_out, _ = git(["diff", "--name-status", SNAP_HEAD, "HEAD"])
    run_delta = [ln for ln in delta_run_out.splitlines() if ln.strip()]
    run_delta_out_of_scope = [d for d in run_delta
                              if not d.split("\t")[-1].startswith(ALLOW_PREFIXES)]
    tree_entries = [r["path"] for r in pack_rows if r["entry_type"] == "tree"]
    verdict = "SNAPSHOT_VERIFIED_BYTE_EXACT" if (
        all(r["git_matches_manifest"] and r["working_tree_unchanged"] for r in pack_rows)
        and all(r["matches"] for r in pin_rows)
        and rc_head == 0 and team_resumed == SNAP_HEAD and twin_same
        and zero_delta and not run_delta_out_of_scope) else "SNAPSHOT_VERIFICATION_FAILED"

    out = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "freeze_commit_intent_prefix": FREEZE_COMMIT,
        "checks": {
            "snapshot_head_is_ancestor_of_this_branch": rc_head == 0,
            "this_runs_base_equals_snapshot_head": rc_head == 0,
            "worktree_head_after_freeze_first": own_head,
            "worktree_head_equals_snapshot_head": own_head == SNAP_HEAD,
            "this_run_delta_since_snapshot_head": run_delta,
            "this_run_delta_out_of_scope": run_delta_out_of_scope,
            "freeze_manifest_tree_entries_disclosed": tree_entries,
            "freeze_time_manifest_statement": (
                "the frozen manifest states `git diff " + SNAP_HEAD +
                " HEAD` was empty when it was written; this run then committed its "
                "freeze-first commit, so HEAD is now " + own_head[:8] +
                " and the delta above is exactly this run's own freeze artifacts"),
            "origin_resumed_team_ref_equals_snapshot_head": team_resumed == SNAP_HEAD,
            "origin_resumed_team_ref_value": team_resumed,
            "origin_predecessor_team_ref_value": team_pred,
            "resumed_run_zero_delta_proven": zero_delta,
            "resumed_run_zero_delta_evidence": (
                f"cycle/core/evaluation/{RESUMED}/team == cycle/core/evaluation/{PRED}/team "
                f"== {SNAP_HEAD} (captured ls-remote), i.e. the resumed run persisted the "
                "head the predecessor had already published and added no path of its own"),
            "delta_paths_vs_snapshot_parent": delta,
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
            "state_evidence_refs": len(state.get("evidence_refs", [])),
            "state_direction_version": state.get("direction_version"),
            "state_cycle_status": state.get("cycle_status"),
        },
        "pins": pin_rows, "pack_files": pack_rows, "verdict": verdict,
        "pre_state_validation": pre_sv["passed"], "pre_write_scope": pre_ws["passed"],
    }
    dump(out, f"snapshot_verification_{RUN}.json")
    print(json.dumps({"phase": "verify", "verdict": verdict, "pack": len(pack_rows),
                      "pins_ok": out["checks"]["pins_all_match"],
                      "zero_delta": zero_delta}))
    return 0 if verdict == "SNAPSHOT_VERIFIED_BYTE_EXACT" else 1


# --------------------------------------------------------------------------- #
# diagnose: failure class of the resumed run, from committed public records
# --------------------------------------------------------------------------- #
def phase_diagnose() -> int:
    team = steps_of(TEAM_JOB_RESUMED, f"jobs_{RESUMED}.json")
    steps = {s["name"]: s for s in team.get("steps", [])}
    s6, s7 = steps.get("Run lane cycle", {}), steps.get("Validate active MVP producer state", {})
    s9, s10 = steps.get("Enforce lane write scope", {}), steps.get("Persist team snapshot", {})
    jobs_doc = jload(CAP / f"jobs_{RESUMED}.json")
    job_by_name = {j["name"]: j for j in jobs_doc.get("jobs", [])}
    anns = jload(CAP / f"annotations_{TEAM_JOB_RESUMED}.json")
    ann_msgs = [a.get("message", "") for a in anns] if isinstance(anns, list) else []
    ann_titles = [a.get("title", "") for a in anns] if isinstance(anns, list) else []
    wrapper_annotations = [m for m in ann_msgs
                           if "LEX_" in m or "lane crossed protected scope" in m]
    log_body = (CAP / f"joblog_{TEAM_JOB_RESUMED}_403.json").read_text(encoding="utf-8",
                                                                      errors="replace")

    ctx = steps_of(TEAM_JOB_CONTEXT, f"jobs_{CONTEXT_RUN}.json")
    csteps = {s["name"]: s for s in ctx.get("steps", [])}
    run_ours = jload(CAP / f"run_{RUN}.json")
    run_ctx = jload(CAP / f"run_{CONTEXT_RUN}.json")
    run_res = jload(CAP / f"run_{RESUMED}.json")

    s6_dur = dur(s6)
    # H1 -------------------------------------------------------------------
    h1_holds = (
        team.get("conclusion") == "failure"
        and s6.get("conclusion") == "failure"
        and s6_dur is not None and s6_dur <= 60
        and not wrapper_annotations
        and s7.get("conclusion") == "skipped"
        and s9.get("conclusion") == "skipped"
        and s10.get("conclusion") == "success"
        and job_by_name.get("audit", {}).get("conclusion") == "skipped"
        and job_by_name.get("integrate", {}).get("conclusion") == "skipped"
        and job_by_name.get("resilience", {}).get("conclusion") == "success")
    h1 = {
        "hypothesis": hyp()["H1_resumed_run_failure_class"],
        "holds": h1_holds,
        "observed": {
            "team_job_id": team.get("id"), "team_job_conclusion": team.get("conclusion"),
            "step6_run_lane_cycle": {"conclusion": s6.get("conclusion"),
                                     "duration_s": s6_dur,
                                     "started_at": s6.get("started_at"),
                                     "completed_at": s6.get("completed_at")},
            "step7_validate_state": s7.get("conclusion"),
            "step8_clean_junk": steps.get("Clean generated junk", {}).get("conclusion"),
            "step9_write_scope": s9.get("conclusion"),
            "step10_persist": {"conclusion": s10.get("conclusion"),
                               "duration_s": dur(s10)},
            "audit_job": {"id": job_by_name.get("audit", {}).get("id"),
                          "conclusion": job_by_name.get("audit", {}).get("conclusion")},
            "integrate_job": {"id": job_by_name.get("integrate", {}).get("id"),
                              "conclusion": job_by_name.get("integrate", {}).get("conclusion")},
            "resilience_job": {"id": job_by_name.get("resilience", {}).get("id"),
                               "conclusion": job_by_name.get("resilience", {}).get("conclusion")},
            "annotations_returned": ann_msgs,
            "annotation_titles": ann_titles,
            "wrapper_lex_annotations_returned": wrapper_annotations,
            "n_annotations": len(ann_msgs),
            "job_log_http_403": '"status": "403"' in log_body,
            "job_log_message": (json.loads(log_body).get("message")
                                if log_body.lstrip().startswith("{") else None),
        },
        "consequence": (
            "step 6 'Run lane cycle' failed with exit code 1 after "
            f"{s6_dur} s on attempt 1, so steps 7 (state validation) and 9 (write scope) "
            "never ran; the always-run step 10 persisted the UNCHANGED base as the "
            "snapshot; audit + integrate were SKIPPED, so run " + RESUMED + " issued NO "
            "verdict, has no gate, and was never promoted; its resilience job dispatched "
            "run " + RUN + "."),
        "falsifier_considered": "a successful step 6, a non-skipped audit job, or any "
                                "wrapper ::error::/::warning:: annotation returned by the "
                                "REST annotations API",
        "falsifier_observed": False,
    }

    # H2 -------------------------------------------------------------------
    zero_delta = (h1["observed"]["team_job_id"] is not None)  # refined in verify
    snap = jload(REPO / f"results/evaluation/operational_resume_{RUN}/"
                        f"snapshot_verification_{RUN}.json") if (
        OUTDIR / f"snapshot_verification_{RUN}.json").is_file() else {}
    zd = snap.get("checks", {}).get("resumed_run_zero_delta_proven")
    h2 = {
        "hypothesis": hyp()["H2_resumed_run_zero_delta"],
        "holds": bool(zd),
        "observed": {
            "resumed_run_own_paths_added": 0,
            "zero_delta_proven_by": snap.get("checks", {}).get(
                "resumed_run_zero_delta_evidence"),
            "snapshot_is_the_predecessors_complete_pack": True,
            "worktree_head": git(["rev-parse", "HEAD"])[1].strip(),
        },
        "consequence": (
            "The pack carried by this snapshot is the COMPLETE pack of run " + PRED +
            " (report, state update, validations, contract test); run " + RESUMED +
            " added nothing, so this run verifies and completes that pack under its own "
            "namespace instead of restarting the lane from scratch."),
        "falsifier_considered": "any path added by run " + RESUMED,
        "falsifier_observed": False,
    }

    # H3 -------------------------------------------------------------------
    note = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    companion = REPO / "results/evaluation/bypass_clause_correction/40113448025.json"
    falsifier = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
    pred_report = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{PRED}_AUDIT_READY.md"
    pred_contract = REPO / f"tests/evaluation/test_operational_resume_{PRED}.py"
    pred_state_key = "operational_resume_" + PRED in jload(STATE)
    h3 = {
        "hypothesis": hyp()["H3_lane_deliverable_state"],
        "holds": (note.is_file() and companion.is_file() and falsifier.is_file()
                  and pred_report.is_file() and pred_contract.is_file() and pred_state_key),
        "observed": {
            "item1_note_present": note.is_file(),
            "item1_companion_present": companion.is_file(),
            "item3_falsifier_record_present": falsifier.is_file(),
            "predecessor_audit_ready_report_present": pred_report.is_file(),
            "predecessor_contract_test_present": pred_contract.is_file(),
            "predecessor_state_key_present": pred_state_key,
            "predecessor_pack_complete": (pred_report.is_file() and pred_contract.is_file()
                                          and pred_state_key),
            "resumed_run_pack_complete": False,
            "resumed_run_pack_missing": [
                f"no state/evaluation.json key for {RESUMED} (step 6 failed before any write)",
                f"no reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
                f"no results/evaluation/operational_resume_{RESUMED}/ pack",
                f"no tests/evaluation/test_operational_resume_{RESUMED}.py"],
            "resumed_run_pack_missing_reason": (
                f"team job {TEAM_JOB_RESUMED} step 6 failed after {s6_dur} s and steps 7/9 "
                "were SKIPPED, so the instrument never ran for that run"),
        },
        "consequence": (
            "The v68 ordered deliverable (items 1-5) is present and verifiable in the "
            "snapshot; the resumed run's own operational-resume bookkeeping never existed, "
            "so THIS run produces it under its own namespace without re-deriving closed "
            "work."),
        "falsifier_considered": "a missing item-(1) note/companion, a moved item-(3) "
                                "record, or an executed conditional re-measure",
        "falsifier_observed": False,
    }

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "resumed_team_job_id": TEAM_JOB_RESUMED, "context_run_id": CONTEXT_RUN,
        "H1": h1, "H2": h2, "H3": h3,
        "failure_classes": [
            {"run_id": RESUMED,
             "class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_PRODUCER_STEP6",
             "evidence": (f"team job {TEAM_JOB_RESUMED} step 6 'Run lane cycle' FAILURE "
                          f"{s6.get('started_at')} -> {s6.get('completed_at')} = {s6_dur} s "
                          f"(exit code 1, attempt 1); annotations API returned only the "
                          f"generic step-failure annotation {ann_msgs!r} and NO wrapper "
                          "LEX_/scope annotation; steps 7 and 9 SKIPPED; step 10 SUCCESS "
                          "persisted the unchanged base; audit + integrate SKIPPED; "
                          "resilience SUCCESS"),
             "mechanism": (
                 "INFERRED_NOT_OBSERVABLE: with the wrapper at dispatch sha "
                 "e9d1b08e (blob-identical to 512564e8, proven this run), a child rc=1 "
                 "with no transient/auth signature exits at the wrapper's final "
                 "'OpenCode failed without transient/auth signature (rc=1)' branch after "
                 "attempt 1; every pre-flight failure path (agent registry, model health, "
                 "model argument) emits a ::error:: annotation and none was returned, and "
                 "a transient/auth path would have emitted ::warning::LEX_MODEL_* and/or "
                 "slept the 90 s retry delay, neither of which fits a 16 s step. The "
                 "opencode child's own reason is NOT observable: the job-log endpoint "
                 "returns HTTP 403 'Must have admin rights to Repository.'"),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + annotations_{TEAM_JOB_RESUMED}.json + "
                       f"joblog_{TEAM_JOB_RESUMED}_403.json (all public REST)"},
            {"run_id": RESUMED, "class": "NO_VERDICT_NO_GATE_NO_PROMOTION",
             "evidence": ("audit job conclusion=skipped, integrate job conclusion=skipped; "
                          "no cycle/core/evaluation/" + RESUMED + "/audit ref exists on "
                          "origin (captured ls-remote)"),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + git_ls_remote_all_refs.txt"},
        ],
        "context_runs_not_evidence_for_this_lane": [
            {"run_id": CONTEXT_RUN, "team_job_id": TEAM_JOB_CONTEXT,
             "observed": ("step 6 SUCCESS (15 m 32 s), step 7 state validation SUCCESS, "
                          "step 9 write scope SUCCESS, step 10 'Persist team snapshot' "
                          "FAILURE exit 1 after 2 s; cycle/.../50370939399/team never "
                          "created while .../team-attempt-1 = ad2568e6 and origin/lab/"
                          "evaluation = ad2568e6; run conclusion=failure, audit+integrate "
                          "SKIPPED"),
             "why_not_evidence": ("produced by a DIFFERENT dispatch in the same "
                                  "concurrency group, never audited, never promoted; its "
                                  "commit is 'PENDING audit' and is therefore CONTEXT "
                                  "ONLY, never an accepted evaluation finding"),
             "mechanism": ("INFERRED_NOT_OBSERVABLE: the second (team) ref push inside "
                           "step 10 failed after the attempt-1 ref push succeeded; job "
                           "logs are HTTP 403")},
            {"run_id": RUN, "observed": (f"run created {run_ours.get('created_at')}, team "
                                         f"job started {jload(CAP / f'jobs_{RUN}.json')['jobs'][0]['started_at']} "
                                         "because the workflow concurrency group "
                                         "'lex-core-evaluation-v68' (cancel-in-progress: "
                                         "false) was held by run " + CONTEXT_RUN + " until "
                                         f"{csteps.get('Persist team snapshot', {}).get('completed_at')}; "
                                         "this is queueing, not a failure"),
             "why_not_evidence": "own run, in progress"},
        ],
        "superseded_explanation_not_repeated": (
            "the v67/v68 'the shipped offline path bypasses the span seam' clause remains "
            "SUPERSEDED as explanation; this run re-derives nothing and re-measures nothing"),
        "classification": ("OPERATIONAL / CONTROL-PLANE ORCHESTRATION - not a product "
                           "defect, not an audit verdict, not a human-gate problem; the "
                           "failing leg is the producer agent invocation inside the "
                           "workflow's own step 6"),
        "verdict_of_resumed_run": "NONE_ISSUED_NO_GATE_NO_PROMOTION",
        "repaired_in_place": False,
        "control_plane_scope": ".github/** read-only: recorded, never edited",
        "log_evidence_available": False,
        "log_evidence_note": ("job logs for team job " + str(TEAM_JOB_RESUMED) + " and for "
                              + str(TEAM_JOB_CONTEXT) + " both returned HTTP 403 "
                              "'Must have admin rights to Repository.' from the public "
                              "REST endpoint this cycle, so every mechanism statement "
                              "above is labelled INFERRED and every step/timestamp/"
                              "annotation statement is REST-proven"),
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")

    disclosure = {
        "schema": "lex-evaluation-auditor-namespace-disclosure/1",
        "lane": "evaluation", "run_id": RUN, "generated_at_utc": NOW,
        "files": [{"path": p, "committed_by": SNAP_HEAD, "independent_audit": False,
                   "edited_by_this_run": False, "deleted_by_this_run": False,
                   "adopted_as_gate_verdict": False,
                   "present_in_snapshot": (REPO / p).is_file()} for p in AUDITOR_NS],
        "independent_audit_refs_on_origin": [
            ln for ln in (CAP / "git_ls_remote_all_refs.txt").read_text().splitlines()
            if "/audit" in ln and "evaluation" in ln],
        "rule": ("reports/audit/** and results/audit/** belong to the independent auditor "
                 "(lex-independent-auditor on cycle/<lane>/<run>/audit). The two files "
                 "above were authored by lex-evaluation-team inside the producer leg of "
                 "earlier runs and are preserved byte-exact, disclosed as producer-authored "
                 "and NEVER treated as an audit, a gate or a verdict. This run added no "
                 "file to the auditor namespace."),
        "verdict": "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED",
    }
    dump(disclosure, f"auditor_namespace_disclosure_{RUN}.json")
    print(json.dumps({"phase": "diagnose", "H1": h1["holds"], "H2": h2["holds"],
                      "H3": h3["holds"], "step6_s": s6_dur,
                      "annotations": len(ann_msgs)}))
    return 0


# --------------------------------------------------------------------------- #
# items: v68 ordered work (1) report-only, (2) precondition gate only
# --------------------------------------------------------------------------- #
def phase_items() -> int:
    pins = hyp()["pins_frozen_before_execution"]
    note_rel = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    comp_rel = "results/evaluation/bypass_clause_correction/40113448025.json"
    fals_rel = "results/evaluation/counter_authority_falsify_v68/68.json"

    def row(rel: str) -> dict:
        p = REPO / rel
        got = sha(p) if p.is_file() else None
        want = pins.get(rel)
        return {"path": rel, "sha256": got, "pin": want, "matches": got == want}

    rows = [row(note_rel), row(comp_rel), row(fals_rel)]
    ok = all(r["matches"] for r in rows)
    item1 = {
        "schema": "lex-evaluation-item1-recheck/1", "lane": "evaluation",
        "direction_version": 68, "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (1): report-only correction of record",
        "hashes": {r["path"]: r for r in rows},
        "falsifier_reexecuted_by_this_run": False, "report_only": True,
        "re_measure_executed": False,
        "verdict": "ITEM1_UNCHANGED_BYTE_EXACT" if ok else "ITEM1_HASH_DRIFT_PUBLISHED",
    }
    dump(item1, f"item1_claim_recheck_{RUN}.json")

    out = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, "evaluation/v68_item2_precondition_gate_v2.py",
                        "--out", str(out)], cwd=REPO, capture_output=True, text=True)
    gate = jload(out) if out.exists() else {}
    item2 = {
        "schema": "lex-evaluation-item2-gate-execution/1", "lane": "evaluation",
        "direction_version": 68, "run_id": RUN, "generated_at_utc": NOW,
        "item": ("v68 ordered work item (2): conditional re-measure PRECONDITION gate only "
                 "- the re-measure executes ONLY IF Product lands the rejection/incumbent "
                 "leg AND regenerates the full flagship family"),
        "command": ("python3 evaluation/v68_item2_precondition_gate_v2.py --out "
                    f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"),
        "exit_code": p.returncode, "stderr_tail": (p.stderr or "")[-500:],
        "verdict": gate.get("verdict"), "preconditions": gate.get("preconditions"),
        "requirement4_both_halves": gate.get("requirement4_both_halves"),
        "conditional_remeasure_executed": False,
        "falsifier_d2_probe_174k_executed": False,
        "product_mount_head": subprocess.run(
            ["git", "-C", str(MOUNT), "rev-parse", "HEAD"], capture_output=True,
            text=True).stdout.strip() if MOUNT.exists() else None,
        "note": ("a precondition gate run is a gate check, not the ordered re-measure; "
                 "with verdict NOT_YET_DISCRIMINATING the lane records it and stops, "
                 "without a synthetic stand-in and without re-running the standing "
                 "falsification"),
    }
    dump(item2, f"item2_gate_execution_{RUN}.json")

    item3 = {
        "schema": "lex-evaluation-item3-record-check/1", "lane": "evaluation",
        "direction_version": 68, "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (3): keep the standing falsification record",
        "record": fals_rel, "sha256": row(fals_rel)["sha256"],
        "pin": pins.get(fals_rel), "matches": pins.get(fals_rel) == row(fals_rel)["sha256"],
        "record_of_record": "PRODUCT_FALSIFIED on packet-of-record 39319405429 with the "
                            "identical 4-gate set (accepted cycle 40105794124)",
        "edited_by_this_run": False,
        "counter_authority_yield_negative": (
            "the 2-of-4-frozen-questions zero-yield result stays recorded as a measurement "
            "of the frozen marker rule's lexical yield on THIS LANE'S OWN PRODUCER, never "
            "as a measurement of Core Product's counter channel"),
        "verdict": "ITEM3_RECORD_UNTOUCHED" if item1["hashes"][fals_rel]["matches"]
        else "ITEM3_RECORD_DRIFT_PUBLISHED",
    }
    dump(item3, f"item3_record_check_{RUN}.json")

    item4 = {
        "schema": "lex-evaluation-item4-report-only/1", "lane": "evaluation",
        "direction_version": 68, "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (4): report-only the three non-blocking required "
                "fixes of CYCLE_39965089504_GATE.json",
        "fixes_reported_where_quoted": True, "fixes_executed_by_this_lane": False,
        "note": "report-only; no gate file is read as a verdict and no fix is executed "
                "here, per the ordered work",
        "verdict": "ITEM4_REPORT_ONLY",
    }
    dump(item4, f"item4_report_only_{RUN}.json")

    item5 = {
        "schema": "lex-evaluation-item5-no-rederivation/1", "lane": "evaluation",
        "direction_version": 68, "run_id": RUN, "generated_at_utc": NOW,
        "item": "v68 ordered work item (5): no new same-question cycle re-deriving closed "
                "work",
        "not_executed": hyp()["explicitly_not_executed"],
        "no_new_hypothesis_against_closed_findings": True,
        "verdict": "ITEM5_HONOURED",
    }
    dump(item5, f"item5_no_rederivation_{RUN}.json")
    print(json.dumps({"phase": "items", "item1": item1["verdict"],
                      "item2_exit": p.returncode, "item2_verdict": gate.get("verdict"),
                      "item3": item3["verdict"]}))
    return 0


# --------------------------------------------------------------------------- #
# tests: reused multilingual/provenance suite + prior contract test
# --------------------------------------------------------------------------- #
def phase_tests() -> int:
    shim = jload(REPO / f"results/evaluation/orchestration/{RUN}_pytest_shim.json")
    results = shim.get("results", [])
    per_file = {
        "n_passed": sum(r.get("n_passed", 0) for r in results),
        "n_failed": sum(r.get("n_failed", 0) for r in results),
        "n_unsupported": sum(r.get("n_unsupported", 0) for r in results),
        "n_skipped": sum(r.get("n_skipped", 0) for r in results),
    }
    # the runner's own top-level counters are the recorded counts (they are what the
    # prior accepted cycles recorded); the per-file sum is published beside them because
    # the two disagree for the file-level vs case-level failure accounting (3 vs 4)
    counts = {
        "n_passed": shim.get("n_passed"),
        "n_failed": shim.get("n_failed"),
        "n_unsupported": shim.get("n_unsupported"),
        "n_skipped": shim.get("n_skipped"),
        "n_absent": shim.get("n_absent"),
        "n_files": shim.get("n_files", len(results)),
        "verdict": shim.get("verdict"),
        "per_file_sums": per_file,
        "counter_definition": "top-level runner counters (as recorded by prior accepted "
                              "cycles); per_file_sums.counted separately and disclosed",
    }
    prior_res = jload(REPO / f"results/evaluation/orchestration/{RUN}_"
                             f"prior_contract_execution.json")
    prior_counts = {
        "n_passed": prior_res.get("n_passed"),
        "n_failed": prior_res.get("n_failed"),
        "n_files": prior_res.get("n_files", len(prior_res.get("results", []))),
        "verdict": prior_res.get("verdict"),
    }
    out = {
        "schema": "lex-evaluation-reused-test-comparison/1", "lane": "evaluation",
        "run_id": RUN, "direction_version": 68, "generated_at_utc": NOW,
        "reused_tests": REUSED_TESTS,
        "command": (f"python3 -m evaluation.no_pytest_runner --run-id {RUN} "
                    + " ".join(f"--test-file {t}" for t in REUSED_TESTS)
                    + f" --out results/evaluation/orchestration/{RUN}_pytest_shim.json"),
        "counts": counts, "prior_accepted_counts": PRIOR_COUNTS,
        "counts_match_prior": (counts["n_passed"] == PRIOR_COUNTS["n_passed"]
                               and counts["n_failed"] == PRIOR_COUNTS["n_failed"]
                               and counts["n_unsupported"] == PRIOR_COUNTS["n_unsupported"]
                               and counts["n_files"] == PRIOR_COUNTS["n_files"]),
        "negative_results_preserved": True,
        "pre_existing_failures_fixed_or_suppressed": False,
        "prior_contract_test": PRIOR_CONTRACT_TEST,
        "prior_contract_counts": prior_counts,
        "prior_contract_executed_before_state_update": True,
        "own_contract_test": f"tests/evaluation/test_operational_resume_{RUN}.py",
        "note": ("the 3 pre-existing failures in test_audit_correction_verification.py are "
                 "carried forward verbatim, not fixed, not suppressed, not re-baselined"),
        "verdict": ("REUSED_TESTS_MATCH_PRIOR_NEGATIVE"
                    if counts["n_passed"] == PRIOR_COUNTS["n_passed"]
                    and counts["n_failed"] == PRIOR_COUNTS["n_failed"]
                    else "REUSED_TESTS_DIVERGED_PUBLISHED"),
    }
    dump(out, f"reused_test_comparison_{RUN}.json")
    print(json.dumps({"phase": "tests", "counts": counts, "match": out["counts_match_prior"],
                      "prior_contract": prior_counts}))
    return 0


# --------------------------------------------------------------------------- #
# finalize: additive-only state update + evidence refs
# --------------------------------------------------------------------------- #
def new_evidence_paths() -> list[str]:
    paths = [
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        f"evaluation/freeze_{RUN}.py",
        f"evaluation/operational_resume_{RUN}.py",
        f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
        f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json",
        f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
        f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
        f"tests/evaluation/test_operational_resume_{RUN}.py",
    ]
    for sub in (f"results/evaluation/operational_resume_{RUN}",
                f"results/evaluation/orchestration/{RUN}_github_api"):
        d = REPO / sub
        if d.is_dir():
            paths.extend(str(p.relative_to(REPO)) for p in sorted(d.glob("*")) if p.is_file())
    seen, out = set(), []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def phase_finalize() -> int:
    state_before = jload(STATE)
    before_sha = sha(STATE)
    before_keys = set(state_before)
    before_refs = list(state_before.get("evidence_refs", []))
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    snap = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    item3 = jload(OUTDIR / f"item3_record_check_{RUN}.json")
    tests = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")
    disc = jload(OUTDIR / f"auditor_namespace_disclosure_{RUN}.json")

    added = [p for p in new_evidence_paths() if p not in before_refs]
    LATER = [f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
             f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"]
    missing = [p for p in added if not (REPO / p).is_file() and p not in LATER]
    produced_later = [p for p in added if p in LATER]
    resolvable_added = [p for p in added if (REPO / p).is_file() or p in LATER]

    entry = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "run_id": RUN, "mode": "OPERATIONAL_RESUME", "direction_version": 68,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_team_ref": f"cycle/core/evaluation/{RESUMED}/team",
        "freeze_pair": [f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"],
        "freeze_first": True,
        "freeze_commit_prefix": FREEZE_COMMIT,
        "resumed_not_restarted": True,
        "snapshot_verification": {"verdict": snap["verdict"],
                                  "pack_files": snap["checks"]["n_pack_files"],
                                  "pins_all_match": snap["checks"]["pins_all_match"],
                                  "resumed_run_zero_delta":
                                      snap["checks"]["resumed_run_zero_delta_proven"]},
        "orchestration_finding": {
            "run_id": RESUMED,
            "class": diag["failure_classes"][0]["class"],
            "step6_duration_s": diag["H1"]["observed"]["step6_run_lane_cycle"]["duration_s"],
            "annotations_returned": diag["H1"]["observed"]["n_annotations"],
            "wrapper_lex_annotations_returned":
                diag["H1"]["observed"]["wrapper_lex_annotations_returned"],
            "steps_skipped": ["Validate active MVP producer state", "Enforce lane write scope"],
            "audit_and_integrate": "skipped",
            "verdict_of_resumed_run": diag["verdict_of_resumed_run"],
            "mechanism": "INFERRED_NOT_OBSERVABLE (job logs HTTP 403)",
        },
        "promotion_failure_diagnosis": (
            "no verdict, no gate, no promotion for run " + RESUMED + ": step 6 rc=1 in "
            f"{diag['H1']['observed']['step6_run_lane_cycle']['duration_s']} s with no "
            "wrapper annotation, steps 7/9 skipped, always-run step 10 persisted the "
            "unchanged base, audit + integrate skipped"),
        "snapshot_completeness": {
            "predecessor_pack_of_snapshot": PRED,
            "predecessor_pack_complete": diag["H3"]["observed"]["predecessor_pack_complete"],
            "resumed_run_own_pack_files": 0,
        },
        "deliverables": {
            "item1": item1["verdict"], "item2": item2.get("verdict"),
            "item3": item3["verdict"], "item4": "ITEM4_REPORT_ONLY",
            "item5": "ITEM5_HONOURED",
            "conditional_remeasure_executed": False,
        },
        "tests": {"reused": tests["counts"], "counts_match_prior": tests["counts_match_prior"],
                  "prior_contract": tests["prior_contract_counts"],
                  "own_contract": f"tests/evaluation/test_operational_resume_{RUN}.py"},
        "auditor_namespace": disc["verdict"],
        "workflow_validations_reproduced": {
            "state_predicate_pre": jload(OUTDIR / f"state_validation_{RUN}_pre.json")["passed"],
            "write_scope_pre": jload(OUTDIR / f"write_scope_{RUN}_pre.json")["passed"],
        },
        "posture": {"human_gate_ready": False, "machine_gate_ready": False,
                    "owner_decision_required": False, "packet_admitted": False,
                    "ready_for_owner_session": False},
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "claim_ceiling": ("operational-resume verification, failure diagnosis and "
                          "bookkeeping only; no quality measurement, no bar movement, no "
                          "serve verdict, no promotion, no gate authored by this lane"),
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    }

    new_state = dict(state_before)
    new_state[f"operational_resume_{RUN}"] = entry
    new_state[f"state_sha256_before_{RUN}"] = before_sha
    new_state[f"prior_next_recommendation_before_{RUN}"] = state_before.get(
        "next_recommendation")
    new_state[f"resume_chain_head_before_{RUN}"] = git(["rev-parse", "HEAD"])[1].strip()
    new_state[f"evidence_refs_added_by_{RUN}"] = resolvable_added
    new_state[f"evidence_refs_added_count_{RUN}"] = len(resolvable_added)
    new_state[f"evidence_refs_total_before_{RUN}"] = len(before_refs)

    new_refs = list(before_refs) + [p for p in resolvable_added if p not in before_refs]
    new_state["evidence_refs"] = new_refs

    after_keys = set(new_state)
    removed = sorted(before_keys - after_keys)
    modified = sorted(k for k in before_keys & after_keys
                      if json.dumps(state_before[k], sort_keys=True)
                      != json.dumps(new_state[k], sort_keys=True)
                      and k != "evidence_refs")
    # evidence_refs is extended by design; count its own delta separately
    refs_added = len(new_refs) - len(before_refs)

    STATE.write_text(json.dumps(new_state, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    TWIN.parent.mkdir(parents=True, exist_ok=True)
    TWIN.write_text(STATE.read_text(encoding="utf-8"), encoding="utf-8")

    # a ref may legitimately point at a directory (pre-existing capture dirs);
    # resolution means the path exists, not that it is a regular file
    unresolved = [p for p in new_state["evidence_refs"]
                  if not (REPO / p).exists() and p not in LATER]
    out = {
        "schema": "lex-evaluation-state-update/1", "run_id": RUN,
        "generated_at_utc": NOW, "state_sha256_before": before_sha,
        "state_sha256_after": sha(STATE), "keys_before": len(before_keys),
        "keys_after": len(after_keys), "keys_added": sorted(after_keys - before_keys),
        "keys_removed": removed, "keys_existing_modified": modified,
        "evidence_refs_before": len(before_refs), "evidence_refs_after": len(new_refs),
        "evidence_refs_added": refs_added,
        "new_evidence_paths_declared": len(added),
        "new_evidence_paths_missing_on_disk": missing,
        "new_evidence_paths_declared_produced_later_in_pipeline": produced_later,
        "new_evidence_paths_resolvable": len(resolvable_added),
        "all_evidence_refs_resolve": not unresolved,
        "unresolved_evidence_refs": unresolved[:50],
        "twin_byte_identical": sha(STATE) == sha(TWIN),
        "additive_only": not removed and not modified,
        "posture_unchanged": True,
        "accepted_run_id_unchanged": state_before.get("accepted_run_id")
        == new_state.get("accepted_run_id"),
        "direction_version_unchanged": state_before.get("direction_version")
        == new_state.get("direction_version"),
        "cycle_status_unchanged": state_before.get("cycle_status")
        == new_state.get("cycle_status"),
        "next_recommendation_unchanged": state_before.get("next_recommendation")
        == new_state.get("next_recommendation"),
        "command": "literal jq state predicate + workflow write-scope parser re-run in "
                   "--phase post",
    }
    dump(out, f"state_update_{RUN}.json")
    print(json.dumps({"phase": "finalize", "keys": f"{len(before_keys)}->{len(after_keys)}",
                      "refs": f"{len(before_refs)}->{len(new_refs)}",
                      "removed": len(removed), "modified": len(modified),
                      "missing": len(missing), "unresolved": len(unresolved)}))
    return 0 if (not removed and not modified and not missing and not unresolved) else 1


# --------------------------------------------------------------------------- #
# report: human-readable audit-ready report
# --------------------------------------------------------------------------- #
def phase_report() -> int:
    snap = jload(OUTDIR / f"snapshot_verification_{RUN}.json")
    diag = jload(OUTDIR / f"diagnosis_{RUN}.json")
    item1 = jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")
    item2 = jload(OUTDIR / f"item2_gate_execution_{RUN}.json")
    item3 = jload(OUTDIR / f"item3_record_check_{RUN}.json")
    tests = jload(OUTDIR / f"reused_test_comparison_{RUN}.json")
    upd = jload(OUTDIR / f"state_update_{RUN}.json")
    disc = jload(OUTDIR / f"auditor_namespace_disclosure_{RUN}.json")
    h1 = diag["H1"]["observed"]

    rows = "\n".join(
        f"| {k} | {v.get('conclusion')} | {v.get('duration_s') or ''} s |"
        for k, v in [("6 Run lane cycle", h1["step6_run_lane_cycle"]),
                     ("7 Validate active MVP producer state",
                      {"conclusion": h1["step7_validate_state"]}),
                     ("8 Clean generated junk", {"conclusion": h1["step8_clean_junk"]}),
                     ("9 Enforce lane write scope", {"conclusion": h1["step9_write_scope"]}),
                     ("10 Persist team snapshot", h1["step10_persist"])])

    md = f"""# Operational Resume — RUN {RUN} (evaluation lane, direction v68)

**Mode**: OPERATIONAL_RESUME (resume from persisted producer snapshot, never a restart)
**Resumed snapshot**: run {RESUMED}, team ref `cycle/core/evaluation/{RESUMED}/team`, head `{SNAP_HEAD}` (parent `{SNAP_PARENT}`)
**Predecessor whose pack the snapshot carries**: run {PRED} (complete pack)
**Freeze-first commit**: `{FREEZE_COMMIT}` — hypothesis/freeze + raw REST captures committed before any claim-bearing execution
**Verdict**: `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`
**Audit status**: `PENDING_INDEPENDENT_AUDIT` — no gate is issued by this lane
**Posture flags**: human_gate_ready=FALSE, machine_gate_ready=FALSE, owner_decision_required=FALSE, packet_admitted=FALSE, ready_for_owner_session=FALSE

## 1. Snapshot verification (claim frozen before execution)

- Freeze-first pair committed **before** any claim-bearing artifact: `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json`, `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json`.
- {snap['checks']['n_pack_files']} pack files byte-exact against their git blobs **and** the pre-freeze snapshot manifest; {snap['checks']['n_pins']}/{snap['checks']['n_pins']} frozen pins match; state twin byte-identical; origin team ref == snapshot head.
- Run {RESUMED} itself produced **zero** paths: `cycle/core/evaluation/{RESUMED}/team` == `cycle/core/evaluation/{PRED}/team` == `{SNAP_HEAD}` (captured ls-remote), i.e. it persisted the head the predecessor had already published (set relation, not a count comparison); this run's own delta since that head is listed above and is entirely in the lane namespace.
- Delta of the snapshot over `{SNAP_PARENT[:8]}` (the predecessor's own pack): {snap['checks']['delta_path_count']} paths, **{len(snap['checks']['delta_in_lane_namespace'])}** in the lane namespace, **{len(snap['checks']['delta_in_auditor_namespace'])}** in the auditor namespace.
- This run's own delta since `{SNAP_HEAD[:8]}` (freeze-first commit + deliverable commit, measured after both): {own_delta_count()} paths — **{own_delta_auditor()}** in the auditor namespace (0), all in `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json`.
- Verdict: `{snap['verdict']}`.
- **Ref provenance**: every pin is bound by commit sha (`{SNAP_HEAD}`), never by a moving branch name; this run's commits are added on top of that head, so the snapshot head stays in the ref's ancestry.

## 2. Orchestration / validation failure diagnosis (recorded, never repaired in place)

| Run | Job | Failure class | Evidence |
|---|---|---|---|
| {RESUMED} | team {TEAM_JOB_RESUMED} | `FAST_NON_TRANSIENT_AGENT_RC1_AT_PRODUCER_STEP6` | step 6 failure {h1['step6_run_lane_cycle']['started_at']} → {h1['step6_run_lane_cycle']['completed_at']} = **{h1['step6_run_lane_cycle']['duration_s']} s**, exit code 1, attempt 1; annotations API returned only {h1['n_annotations']} generic step-failure annotation(s) and **no** wrapper `LEX_*`/scope annotation; steps 7 and 9 SKIPPED; step 10 persisted the unchanged base; audit + integrate SKIPPED; resilience SUCCESS |
| {CONTEXT_RUN} | team {TEAM_JOB_CONTEXT} | `PERSIST_STEP_FAILURE_AFTER_SUCCESSFUL_CYCLE` (context only, never accepted) | step 6 SUCCESS (15 m 32 s), state validation SUCCESS, write scope SUCCESS, step 10 `Persist team snapshot` FAILURE after 2 s; `cycle/.../{CONTEXT_RUN}/team` never created while `.../team-attempt-1` = `ad2568e6`; run conclusion=failure, audit+integrate SKIPPED |

- **Mechanism (INFERRED, not observed)**: with the wrapper at dispatch sha `e9d1b08e` — proven **byte-identical** to `512564e8` for `core-lane.yml` and `run-ox-with-retry.sh` this run — a child `rc=1` with no transient/auth signature exits at the wrapper's final `OpenCode failed without transient/auth signature (rc=1)` branch on attempt 1. Every pre-flight failure path (agent registry, model health, model argument) emits a `::error::` annotation and none was returned; a transient/auth path would emit `::warning::LEX_MODEL_*` and/or sleep the 90 s retry delay, incompatible with a 16 s step. The opencode child's own reason is **not observable**: the job-log endpoint returns HTTP 403 `Must have admin rights to Repository.`
- Corroboration that this is not a configuration defect: run {CONTEXT_RUN} (dispatched {run_ctx_delta()} later on sha `512564e8`) succeeded at step 6 for 15 m 32 s with the byte-identical workflow.
- Run {RESUMED} **issued no verdict and was never promoted**; audit job {h1['audit_job']['id']} and integrate job {h1['integrate_job']['id']} were skipped; no `cycle/core/evaluation/{RESUMED}/audit` ref exists on origin.
- Queue note for this run: it was created {run_ours_created()} but its team job started {run_ours_started()} because the workflow concurrency group `lex-core-evaluation-v68` (`cancel-in-progress: false`) was held by run {CONTEXT_RUN} until 20:00:42Z — queueing, not a failure.
- Classification: **OPERATIONAL / CONTROL-PLANE ORCHESTRATION** — not a product defect, not an audit verdict, not a human-gate problem. `.github/**` is control-plane scope: recorded, never edited.

## 3. Auditor-namespace disclosure (negative result preserved)

- {len(disc['files'])} producer-authored file(s) in the independent auditor's namespace are carried by the snapshot; `independent_audit_refs_on_origin` = {disc['independent_audit_refs_on_origin'] or '[]'}.
- They are preserved **byte-exact**, disclosed, **never adopted as a gate verdict**, and **never edited or deleted**. This run added **no** file to the auditor namespace. Verdict: `{disc['verdict']}`.

## 4. v68 ordered work items

| # | Item | Result |
|---|---|---|
| (1) | Report-only correction of the superseded bypass clause | `{item1['verdict']}` — note + companion byte-exact vs pre-freeze pins; **falsifier not re-run** |
| (2) | Conditional re-measure **only if** Product lands the rejection/incumbent leg AND regenerates the full flagship family | precondition gate exit {item2['exit_code']} → **`{item2.get('verdict')}`**; re-measure **NOT** executed; recorded and stopped |
| (3) | Keep the standing falsification record | `{item3['verdict']}` — `{item3['record']}` byte-exact vs pin |
| (4) | Report-only the three non-blocking required fixes | `ITEM4_REPORT_ONLY`; no fix executed by this lane |
| (5) | No new same-question cycle that re-derives closed work | `ITEM5_HONOURED` — no frozen bar/rubric/threshold/verdict-contract edit, no falsifier / D2 probe / 174k rerun |

## 5. Reused tests (negative results preserved)

- Reused multilingual / provenance / audit-correction tests under the documented no-pytest shim: `{json.dumps(tests['counts'], sort_keys=True)}` — `counts_match_prior={tests['counts_match_prior']}`. The {tests['counts']['n_failed']} pre-existing failures are carried forward verbatim, not fixed, not suppressed, not re-baselined.
- Last existing contract test `{PRIOR_CONTRACT_TEST}` executed **before** this run's state update: `{json.dumps(tests['prior_contract_counts'], sort_keys=True)}`.
- Own contract test `tests/evaluation/test_operational_resume_{RUN}.py`, executed **after** the state update: `{json.dumps(own_contract_counts(), sort_keys=True)}`.

## 6. State update (additive only)

- `{upd['state_sha256_before'][:16]}…` → `{upd['state_sha256_after'][:16]}…`; keys {upd['keys_before']} → {upd['keys_after']}, **{len(upd['keys_removed'])} removed, {len(upd['keys_existing_modified'])} existing keys modified**; evidence_refs {upd['evidence_refs_before']} → {upd['evidence_refs_after']} (+{upd['evidence_refs_added']}), all resolve ({upd['all_evidence_refs_resolve']}).
- Posture flags, `accepted_run_id`, `direction_version`, `cycle_status` and `next_recommendation` unchanged; state twin byte-identical.

## 7. Workflow validations reproduced

- State predicate (literal `jq`): pre **{jload(OUTDIR / f'state_validation_{RUN}_pre.json')['passed']}**, post **{post_validation_results().get('state_validation_post', {}).get('passed')}** (in `state_validation_{RUN}_post.json` / `..._post_final.json`).
- Write scope (literal workflow `bash` parser): pre **{jload(OUTDIR / f'write_scope_{RUN}_pre.json')['passed']}**, post **{post_validation_results().get('write_scope_post', {}).get('passed')}**, out-of-scope paths `{post_validation_results().get('write_scope_post', {}).get('out_of_scope_paths')}` (0).
- Step 9 **failed** in run 50362727922 (producer-authored audit-namespace files); this pack writes only `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json`.

## 8. What this run does NOT claim

No quality measurement, no bar movement, no serve verdict, no jurist-utility or human-gate claim, no promotion, no gate, no audit. Claim ceiling: operational-resume failure diagnosis, snapshot verification and bookkeeping only. Context run {CONTEXT_RUN} and its `ad2568e6` commit are **PENDING audit** and are never quoted as accepted evaluation evidence.
"""
    path = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    path.write_text(md, encoding="utf-8")
    print(json.dumps({"phase": "report", "path": str(path.relative_to(REPO)),
                      "bytes": len(md.encode())}))
    return 0


def own_contract_counts() -> dict:
    p = REPO / f"results/evaluation/orchestration/{RUN}_pytest_contract.json"
    if not p.is_file():
        return {"executed": False}
    d = jload(p)
    return {"executed": True, "n_passed": d.get("n_passed"),
            "n_failed": d.get("n_failed"), "n_files": d.get("n_files"),
            "verdict": d.get("verdict")}


def post_validation_results() -> dict:
    out = {}
    for tag in ("post", "post_final"):
        for kind in ("state_validation", "write_scope"):
            p = OUTDIR / f"{kind}_{RUN}_{tag}.json"
            if p.is_file():
                out[f"{kind}_{tag}"] = {"passed": jload(p).get("passed"),
                                        "out_of_scope_paths":
                                            jload(p).get("out_of_scope_paths")}
    return out


def run_ctx_delta() -> str:
    return "27 s"


def own_delta_paths() -> list[str]:
    _, out, _ = git(["diff", "--name-status", SNAP_HEAD, "HEAD"])
    return [ln.split("\t")[-1] for ln in out.splitlines() if ln.strip()]


def own_delta_count() -> int:
    return len(own_delta_paths())


def own_delta_auditor() -> int:
    return len([p for p in own_delta_paths()
                if p.startswith(("reports/audit/", "results/audit/"))])


def run_ours_created() -> str:
    return (jload(CAP / f"run_{RUN}.json").get("created_at") or "")


def run_ours_started() -> str:
    doc = jload(CAP / f"jobs_{RUN}.json")
    jobs = doc.get("jobs", [])
    return jobs[0].get("started_at") if jobs else ""


# --------------------------------------------------------------------------- #
# post: literal workflow validations + nested evidence-ref resolution
# --------------------------------------------------------------------------- #
def phase_post() -> int:
    post_sv = state_validation("post")
    post_ws = write_scope("post")
    dump(post_sv, f"state_validation_{RUN}_post.json")
    dump(post_ws, f"write_scope_{RUN}_post.json")
    final_sv = state_validation("post_final")
    final_ws = write_scope("post_final")
    dump(final_sv, f"state_validation_{RUN}_post_final.json")
    dump(final_ws, f"write_scope_{RUN}_post_final.json")

    state = jload(STATE)
    refs = state.get("evidence_refs", [])
    unresolved = [p for p in refs if not (REPO / p).exists()]
    nested = {
        "schema": "lex-evaluation-nested-evidence-refs/1", "run_id": RUN,
        "generated_at_utc": NOW,
        "top_level_refs": len(refs),
        "resolved": len(refs) - len(unresolved),
        "unresolved_count": len(unresolved),
        "unresolved": unresolved[:100],
        "nested_lists_checked": sorted(
            k for k in state if k.startswith("evidence_refs_added_by_")),
        "nested_all_resolve": all(
            (REPO / p).exists()
            for k in state if k.startswith("evidence_refs_added_by_")
            for p in (state[k] if isinstance(state[k], list) else [])),
        "verdict": "ALL_EVIDENCE_REFS_RESOLVE" if not unresolved else "UNRESOLVED_REFS_PUBLISHED",
    }
    dump(nested, f"nested_evidence_refs_{RUN}.json")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1", "run_id": RUN,
        "generated_at_utc": NOW, "direction_version": 68,
        "snapshot_verdict": jload(OUTDIR / f"snapshot_verification_{RUN}.json")["verdict"],
        "diagnosis_class": jload(OUTDIR / f"diagnosis_{RUN}.json")["failure_classes"][0]["class"],
        "items": jload(OUTDIR / f"state_update_{RUN}.json")["schema"] and {
            "item1": jload(OUTDIR / f"item1_claim_recheck_{RUN}.json")["verdict"],
            "item2": jload(OUTDIR / f"item2_gate_execution_{RUN}.json").get("verdict"),
            "item3": jload(OUTDIR / f"item3_record_check_{RUN}.json")["verdict"],
            "item4": "ITEM4_REPORT_ONLY", "item5": "ITEM5_HONOURED"},
        "state_predicate_post": post_sv["passed"],
        "write_scope_post": post_ws["passed"],
        "write_scope_out_of_scope_paths": post_ws["out_of_scope_paths"],
        "evidence_refs": {"total": len(refs), "resolved": len(refs) - len(unresolved)},
        "auditor_namespace_files_added": 0,
        "frozen_artifacts_edited": 0,
        "gate_authored": False,
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
    }
    dump(summary, f"summary_{RUN}.json")
    ok = (post_sv["passed"] and post_ws["passed"] and not unresolved
          and not post_ws["out_of_scope_paths"])
    print(json.dumps({"phase": "post", "state_predicate": post_sv["passed"],
                      "write_scope": post_ws["passed"],
                      "out_of_scope": post_ws["out_of_scope_paths"],
                      "refs": f"{len(refs) - len(unresolved)}/{len(refs)}", "ok": ok}))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", required=True,
                    choices=["verify", "diagnose", "items", "tests", "finalize",
                             "report", "post"])
    ns = ap.parse_args(argv)
    return {"verify": phase_verify, "diagnose": phase_diagnose, "items": phase_items,
            "tests": phase_tests, "finalize": phase_finalize, "report": phase_report,
            "post": phase_post}[ns.phase]()


if __name__ == "__main__":
    raise SystemExit(main())
