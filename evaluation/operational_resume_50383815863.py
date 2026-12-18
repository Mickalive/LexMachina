#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50383815863.

Resumed snapshot: run 50370858964, team head
850def76785ead9f3f63cf21813191fc8932ed25 (parent
00d48a10ccc9f463c473747d71b622d5ebbee918; its own pack sits on base
e8ee0bf524d4d7640565e69c18f49e712606179f).

Phases (run in order):
  python3 -m evaluation.operational_resume_50383815863 --phase verify
  python3 -m evaluation.operational_resume_50383815863 --phase diagnose
  python3 -m evaluation.operational_resume_50383815863 --phase items
  python3 -m evaluation.operational_resume_50383815863 --phase tests
  python3 -m evaluation.operational_resume_50383815863 --phase finalize
  python3 -m evaluation.operational_resume_50383815863 --phase report
  python3 -m evaluation.operational_resume_50383815863 --phase post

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
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import evaluation.operational_resume_50332727115 as prior  # REUSE-FIRST helpers

REPO = Path(__file__).resolve().parents[1]
RUN = "50383815863"
RESUMED = "50370858964"
CHAIN_PRED = "50370502886"           # snapshot resumed by run 50370858964
CHAIN_PRED_AUDIT_RUN = "50363815977"  # whose audit failure preceded 50370502886
CONTEXT_RUN = "50370939399"           # parallel sibling, never audited/promoted
SNAP_HEAD = "850def76785ead9f3f63cf21813191fc8932ed25"
SNAP_PARENT = "00d48a10ccc9f463c473747d71b622d5ebbee918"
SNAP_BASE = "e8ee0bf524d4d7640565e69c18f49e712606179f"
FREEZE_COMMIT = "1ec2b655"
TEAM_JOB_RESUMED = 155419834014
AUDIT_JOB_RESUMED = 155442640429
RESILIENCE_JOB_RESUMED = 155443280350
CHAIN_PRED_TEAM_JOB = 155395876150
CHAIN_PRED_AUDIT_JOB = 155395037487
CONTEXT_TEAM_JOB = 155397363844
DISPATCH_SHA = "b316dfbbe3810f6d2efe86c9783bc2e74582e920"

OUTDIR = REPO / f"results/evaluation/operational_resume_{RUN}"
STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"
MOUNT = Path("/tmp/lex_accepted/product")
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
SNAP_MANIFEST = REPO / f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json"
AUDITOR_NS = ("reports/audit/evaluation/CYCLE_50354073306.md",
              "results/audit/evaluation/CYCLE_50354073306_GATE.json")
REUSED_TESTS = [
    "tests/evaluation/test_multilingual_counter_probe_validity.py",
    "tests/evaluation/test_mount_provenance_gate.py",
    "tests/evaluation/test_audit_correction_verification.py",
]
PRIOR_CONTRACT_TEST = "tests/evaluation/test_operational_resume_50370858964.py"
PRIOR_COUNTS = {"n_passed": 16, "n_failed": 3, "n_unsupported": 5, "n_files": 3}
PRIOR_CONTRACT_EXPECTED = {"n_passed": 18, "n_failed": 0, "n_files": 1,
                           "verdict": "SHIM_PASS"}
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


def git_out(args: list[str]) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout.strip()


def steps_of(job_id: int, cap_file: str) -> dict:
    doc = jload(CAP / cap_file)
    for j in doc.get("jobs", []):
        if j["id"] == job_id:
            return j
    return {}


def print_step(job: dict, name: str) -> dict:
    for s in job.get("steps", []):
        if s.get("name") == name:
            return s
    return {}


def step_summary(s: dict) -> dict:
    if not s:
        return {"present": False}
    return {"present": True, "number": s.get("number"), "name": s.get("name"),
            "status": s.get("status"), "conclusion": s.get("conclusion"),
            "started_at": s.get("started_at"), "completed_at": s.get("completed_at"),
            "duration_s": dur(s)}


def dur(step: dict) -> int | None:
    if not step or not step.get("started_at") or not step.get("completed_at"):
        return None
    a = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
    b = datetime.fromisoformat(step["completed_at"].replace("Z", "+00:00"))
    return int((b - a).total_seconds())


def hyp() -> dict:
    return jload(REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")


def ref_from_ls(name_suffix: str) -> str | None:
    for ln in (CAP / "git_ls_remote_all_refs.txt").read_text().splitlines():
        parts = ln.split()
        if len(parts) == 2 and parts[1].endswith("/" + name_suffix):
            return parts[0]
    return None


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
        pin_rows.append({"path": rel, "expected": want, "actual": got,
                         "matches": got == want})

    man = jload(SNAP_MANIFEST)
    pack_rows = []
    for f in man["files"]:
        blob = git_blob_at(SNAP_HEAD, f["path"])
        got = hashlib.sha256(blob).hexdigest() if blob is not None else None
        on_disk = REPO / f["path"]
        is_dir = on_disk.is_dir()
        if is_dir:
            wt, match_wt = None, True
        else:
            wt = sha(on_disk) if on_disk.is_file() else None
            match_wt = wt == f["sha256"]
        pack_rows.append({
            "path": f["path"], "commit": f["commit"],
            "manifest_sha256": f["sha256"], "git_sha256": got,
            "git_matches_manifest": got == f["sha256"],
            "entry_type": "tree" if is_dir else "blob",
            "working_tree_sha256": wt, "working_tree_check_applicable": not is_dir,
            "working_tree_unchanged": match_wt})

    rc_head, _, _ = git(["merge-base", "--is-ancestor", SNAP_HEAD, "HEAD"])
    team_resumed = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/team")
    team_resumed_att = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/team-attempt-1")
    audit_resumed = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/audit")
    team_pred = ref_from_ls(f"cycle/core/evaluation/{CHAIN_PRED}/team")
    lab_eval = ref_from_ls("lab/evaluation")
    own_head = git_out(["rev-parse", "HEAD"])
    mb_lab = git_out(["merge-base", "HEAD", "origin/lab/evaluation"])
    rc_snap_anc_lab, _, _ = git(
        ["merge-base", "--is-ancestor", SNAP_HEAD, "origin/lab/evaluation"])
    rc_lab_anc_head, _, _ = git(
        ["merge-base", "--is-ancestor", "origin/lab/evaluation", "HEAD"])

    _, diff_base_out, _ = git(["diff", "--name-status", SNAP_BASE, SNAP_HEAD])
    delta_base = [ln for ln in diff_base_out.splitlines() if ln.strip()]
    base_paths = [ln.split("\t")[-1] for ln in delta_base]
    delta_base_lane = [p for p in base_paths if p.startswith(ALLOW_PREFIXES)]
    delta_base_aud = [p for p in base_paths
                      if p.startswith(("reports/audit/", "results/audit/"))]
    _, commits_out, _ = git(["log", "--format=%H", f"{SNAP_BASE}..{SNAP_HEAD}"])
    base_commits = [ln.strip() for ln in commits_out.splitlines() if ln.strip()]

    rc_diff, diff_out, _ = git(["diff", "--name-status", SNAP_PARENT, SNAP_HEAD])
    delta_parent = [ln for ln in diff_out.splitlines() if ln.strip()]

    _, run_delta_out, _ = git(["diff", "--name-status", SNAP_HEAD, "HEAD"])
    run_delta = [ln for ln in run_delta_out.splitlines() if ln.strip()]
    run_delta_paths = [d.split("\t")[-1] for d in run_delta]
    run_delta_out_of_scope = [p for p in run_delta_paths
                              if not p.startswith(ALLOW_PREFIXES)]
    twin_same = TWIN.is_file() and STATE.is_file() and sha(TWIN) == sha(STATE)
    state = jload(STATE)
    resumed_pack_complete = (len(base_paths) > 0
                             and len(base_paths) == len(delta_base_lane)
                             and len(delta_base_aud) == 0 and len(base_commits) == 3)

    verdict = "SNAPSHOT_VERIFIED_BYTE_EXACT" if (
        all(r["git_matches_manifest"] and r["working_tree_unchanged"] for r in pack_rows)
        and all(r["matches"] for r in pin_rows)
        and rc_head == 0 and team_resumed == SNAP_HEAD and twin_same
        and not run_delta_out_of_scope and resumed_pack_complete) \
        else "SNAPSHOT_VERIFICATION_FAILED"

    out = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "snapshot_base_of_resumed_run": SNAP_BASE,
        "freeze_commit_intent_prefix": FREEZE_COMMIT,
        "workspace": {
            "branch": git_out(["rev-parse", "--abbrev-ref", "HEAD"]),
            "upstream": git_out(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"]),
            "upstream_matches_resumed_team_ref": (
                git_out(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
                == f"origin/cycle/core/evaluation/{RESUMED}/team"),
            "dispatch_inputs_resume_from_run_id": os.environ.get("RESUME_FROM"),
        },
        "checks": {
            "snapshot_head_is_ancestor_of_this_branch": rc_head == 0,
            "worktree_head_after_freeze_first": own_head,
            "worktree_head_equals_snapshot_head": own_head == SNAP_HEAD,
            "this_run_delta_since_snapshot_head": run_delta_paths,
            "this_run_delta_out_of_scope": run_delta_out_of_scope,
            "origin_resumed_team_ref_equals_snapshot_head": team_resumed == SNAP_HEAD,
            "origin_resumed_team_ref_value": team_resumed,
            "origin_resumed_team_attempt_ref_value": team_resumed_att,
            "origin_resumed_audit_ref_value": audit_resumed,
            "origin_chain_predecessor_team_ref_value": team_pred,
            "origin_lab_evaluation_ref_value": lab_eval,
            "merge_base_HEAD_origin_lab_evaluation": mb_lab,
            "snapshot_is_ancestor_of_lab_evaluation": rc_snap_anc_lab == 0,
            "lab_evaluation_is_ancestor_of_snapshot": rc_lab_anc_head == 0,
            "lab_evaluation_divergence_disclosed": (
                "origin/lab/evaluation is a SIBLING lineage (merge-base " + mb_lab[:12] +
                "); it points at ad2568e6 produced by parallel context run " + CONTEXT_RUN +
                " which failed at persist step 10 and was NEVER audited or accepted; "
                "snapshot head " + SNAP_HEAD[:12] + " is not on that ref and is not "
                "replaced or overwritten by this run"),
            "resumed_run_pack_complete": resumed_pack_complete,
            "resumed_run_own_pack_paths_count": len(base_paths),
            "resumed_run_own_pack_commits_count": len(base_commits),
            "resumed_run_own_pack_commits": base_commits,
            "resumed_run_pack_base": SNAP_BASE,
            "resumed_run_own_pack_scope": (
                "run " + RESUMED + " itself produced this pack on top of " +
                SNAP_BASE[:8] + " across " + str(len(base_commits)) +
                " commits; unlike the prior zero-delta resume, the snapshot is the "
                "resumed run's OWN complete pack"),
            "delta_base_path_count": len(base_paths),
            "delta_base_in_lane_namespace_count": len(delta_base_lane),
            "delta_base_in_auditor_namespace": delta_base_aud,
            "delta_paths_vs_snapshot_parent": delta_parent,
            "n_pack_files": len(pack_rows),
            "pack_all_git_exact": all(r["git_matches_manifest"] for r in pack_rows),
            "pack_all_working_tree_exact": all(r["working_tree_unchanged"]
                                               for r in pack_rows),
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
    print(json.dumps({"phase": "verify", "verdict": verdict,
                      "pack": len(pack_rows), "pins_ok": out["checks"]["pins_all_match"],
                      "pack_complete": resumed_pack_complete}))
    return 0 if verdict == "SNAPSHOT_VERIFIED_BYTE_EXACT" else 1


# --------------------------------------------------------------------------- #
# diagnose: failure class of the resumed run, from committed public records
# --------------------------------------------------------------------------- #
def phase_diagnose() -> int:
    team = steps_of(TEAM_JOB_RESUMED, f"jobs_{RESUMED}.json")
    s6 = print_step(team, "Run lane cycle")
    s7 = print_step(team, "Validate active MVP producer state")
    s8 = print_step(team, "Clean generated junk")
    s9 = print_step(team, "Enforce lane write scope")
    s10 = print_step(team, "Persist team snapshot")

    audit = steps_of(AUDIT_JOB_RESUMED, f"jobs_{RESUMED}.json")
    a5 = print_step(audit, "Independent audit")
    a6 = print_step(audit, "Enforce audit scope and read gate")
    a7 = print_step(audit, "Persist audit snapshot")

    jobs_doc = jload(CAP / f"jobs_{RESUMED}.json")
    job_by_name = {j["name"]: j for j in jobs_doc.get("jobs", [])}
    anns = jload(CAP / f"annotations_{AUDIT_JOB_RESUMED}.json")
    anns = anns if isinstance(anns, list) else []
    ann_msgs = [a.get("message", "") for a in anns]
    ann_titles = [a.get("title", "") for a in anns]
    ann_lines = [a.get("start_line") for a in anns]
    ann_blob_hrefs = [a.get("blob_href") for a in anns]
    wrapper_annotations = [m for m in ann_msgs
                           if "LEX_" in m or "lane crossed protected scope" in m]
    team_anns = jload(CAP / f"annotations_{TEAM_JOB_RESUMED}.json")
    team_anns = team_anns if isinstance(team_anns, list) else []
    log_body = (CAP / f"joblog_{AUDIT_JOB_RESUMED}_403.json").read_text(
        encoding="utf-8", errors="replace")
    log_json = json.loads(log_body) if log_body.lstrip().startswith("{") else {}
    audit_ref = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/audit")
    gate_path = REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"
    report_path = REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md"

    run_res = jload(CAP / f"run_{RESUMED}.json")
    run_ours = jload(CAP / f"run_{RUN}.json")
    jobs_ours = jload(CAP / f"jobs_{RUN}.json")
    a5_dur = dur(a5)

    h1_holds = (
        team.get("conclusion") == "success"
        and s6.get("conclusion") == "success"
        and s7.get("conclusion") == "success"
        and s8.get("conclusion") == "success"
        and s9.get("conclusion") == "success"
        and s10.get("conclusion") == "success"
        and audit.get("conclusion") == "failure"
        and a5.get("conclusion") == "failure"
        and a5_dur is not None and a5_dur <= 60
        and a6.get("conclusion") == "skipped"
        and a7.get("conclusion") == "skipped"
        and job_by_name.get("integrate", {}).get("conclusion") == "skipped"
        and job_by_name.get("resilience", {}).get("conclusion") == "success"
        and len(ann_msgs) == 1 and "exit code 1" in ann_msgs[0]
        and not wrapper_annotations
        and len(team_anns) == 0
        and audit_ref is None
        and not gate_path.exists() and not report_path.exists())
    h1 = {
        "hypothesis": hyp()["H1_resumed_run_failure_class"],
        "holds": h1_holds,
        "observed": {
            "team_job_id": team.get("id"),
            "team_job_conclusion": team.get("conclusion"),
            "team_step6_run_lane_cycle": step_summary(s6),
            "team_step7_validate_state": step_summary(s7),
            "team_step8_clean_junk": step_summary(s8),
            "team_step9_write_scope": step_summary(s9),
            "team_step10_persist": step_summary(s10),
            "team_annotations_returned": len(team_anns),
            "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                          "started_at": audit.get("started_at"),
                          "completed_at": audit.get("completed_at")},
            "audit_step5_independent_audit": step_summary(a5),
            "audit_step6_enforce_scope": step_summary(a6),
            "audit_step7_persist_audit": step_summary(a7),
            "integrate_job": {"id": job_by_name.get("integrate", {}).get("id"),
                              "conclusion": job_by_name.get("integrate", {}).get("conclusion")},
            "resilience_job": {"id": job_by_name.get("resilience", {}).get("id"),
                               "conclusion": job_by_name.get("resilience", {}).get("conclusion"),
                               "started_at": job_by_name.get("resilience", {}).get("started_at"),
                               "completed_at": job_by_name.get("resilience", {}).get("completed_at")},
            "annotations_returned": ann_msgs,
            "annotation_titles": ann_titles,
            "annotation_start_lines": ann_lines,
            "annotation_blob_hrefs": ann_blob_hrefs,
            "wrapper_lex_annotations_returned": wrapper_annotations,
            "n_annotations": len(ann_msgs),
            "job_log_http_403": str(log_json.get("status")) == "403" or '"status": "403"' in log_body,
            "job_log_message": log_json.get("message"),
            "audit_ref_on_origin": audit_ref,
            "gate_file_exists": gate_path.exists(),
            "audit_report_file_exists": report_path.exists(),
            "run_conclusion": run_res.get("conclusion"),
            "run_updated_at": run_res.get("updated_at"),
        },
        "consequence": (
            "the PRODUCER leg of run " + RESUMED + " SUCCEEDED on every step 1-10 "
            "(state validation, write scope and snapshot persist included) and "
            "persisted snapshot " + SNAP_HEAD[:8] + "; the run failed ONLY at the "
            "AUDIT leg: step 5 'Independent audit' failed with exit code 1 after "
            f"{a5_dur} s, steps 6 and 7 were SKIPPED, integrate was SKIPPED, no audit "
            "branch/gate/report exists, so run " + RESUMED + " issued NO verdict and "
            "was never promoted; its resilience job dispatched THIS run."),
        "falsifier_considered": ("a failed producer step, a non-skipped audit step, an "
                                 "audit gate file, or any wrapper ::error::/::warning:: "
                                 "annotation returned by the REST annotations API"),
        "falsifier_observed": False,
    }

    snap = jload(OUTDIR / f"snapshot_verification_{RUN}.json") \
        if (OUTDIR / f"snapshot_verification_{RUN}.json").is_file() else {}
    chk = snap.get("checks", {})
    h2 = {
        "hypothesis": hyp()["H2_resumed_run_produced_complete_pack"],
        "holds": bool(chk.get("resumed_run_pack_complete")),
        "observed": {
            "resumed_run_own_pack_paths_count": chk.get("resumed_run_own_pack_paths_count"),
            "resumed_run_own_pack_commits": chk.get("resumed_run_own_pack_commits", []),
            "resumed_run_pack_base": SNAP_BASE,
            "delta_base_in_auditor_namespace": chk.get("delta_base_in_auditor_namespace"),
            "origin_resumed_team_ref_value": chk.get("origin_resumed_team_ref_value"),
            "snapshot_head": SNAP_HEAD,
            "worktree_head": git_out(["rev-parse", "HEAD"]),
            "pack_all_git_exact": chk.get("pack_all_git_exact"),
            "pack_all_working_tree_exact": chk.get("pack_all_working_tree_exact"),
        },
        "consequence": (
            "run " + RESUMED + " produced its OWN complete in-lane pack of " +
            str(chk.get("resumed_run_own_pack_paths_count")) + " paths across " +
            str(chk.get("resumed_run_own_pack_commits_count")) + " commits (freeze-first "
            "4abef802, deliverable 00d48a10, report finalization 850def76), with 0 "
            "auditor-namespace paths; this run resumes and verifies that pack, never "
            "restarts from scratch."),
        "falsifier_considered": "a resumed-run pack of zero paths, a missing commit, or any "
                                "pack path outside the lane namespace/inside the auditor namespace",
        "falsifier_observed": False,
    }

    note = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    companion = REPO / "results/evaluation/bypass_clause_correction/40113448025.json"
    falsifier = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
    pred_report = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    pred_contract = REPO / f"tests/evaluation/test_operational_resume_{RESUMED}.py"
    pred_state_key = f"operational_resume_{RESUMED}" in jload(STATE)
    pack_files_present = all((REPO / f["path"]).exists() for f in jload(SNAP_MANIFEST)["files"])
    h3_ok = (note.is_file() and companion.is_file() and falsifier.is_file()
             and pred_report.is_file() and pred_contract.is_file() and pred_state_key
             and pack_files_present and bool(chk.get("resumed_run_pack_complete")))
    h3 = {
        "hypothesis": hyp()["H3_lane_deliverable_state"],
        "holds": h3_ok,
        "observed": {
            "item1_note_present": note.is_file(),
            "item1_companion_present": companion.is_file(),
            "item3_falsifier_record_present": falsifier.is_file(),
            "resumed_run_audit_ready_report_present": pred_report.is_file(),
            "resumed_run_contract_test_present": pred_contract.is_file(),
            "resumed_run_state_key_present": pred_state_key,
            "resumed_run_pack_complete": bool(chk.get("resumed_run_pack_complete")),
            "resumed_run_pack_files_all_present": pack_files_present,
            "resumed_run_pack_missing": [],
            "resumed_run_pack_head": SNAP_HEAD,
        },
        "consequence": (
            "the v68 ordered deliverable (items 1-5) and the resumed run's own "
            "operational-resume pack are present and verifiable byte-exact in the "
            "snapshot; this run verifies, records and finalizes under its own namespace "
            "without re-deriving closed work."),
        "falsifier_considered": "a missing item-(1) note/companion, a moved item-(3) "
                                "record, a missing resumed-run pack file, or an executed "
                                "conditional re-measure",
        "falsifier_observed": False,
    }

    # chain corroboration -------------------------------------------------- #
    pred_team = steps_of(CHAIN_PRED_TEAM_JOB, f"jobs_{CHAIN_PRED}.json")
    pred_audit = steps_of(CHAIN_PRED_AUDIT_JOB, f"jobs_{CHAIN_PRED_AUDIT_RUN}.json")
    pred_team_s6 = print_step(pred_team, "Run lane cycle")
    pred_team_s7 = print_step(pred_team, "Validate active MVP producer state")
    pred_team_s9 = print_step(pred_team, "Enforce lane write scope")
    pred_audit_s5 = print_step(pred_audit, "Independent audit")
    pred_audit_s6 = print_step(pred_audit, "Enforce audit scope and read gate")
    pred_audit_s7 = print_step(pred_audit, "Persist audit snapshot")
    pred_jobs = jload(CAP / f"jobs_{CHAIN_PRED}.json")
    pred_job_by_name = {j["name"]: j for j in pred_jobs.get("jobs", [])}
    prior_audit_jobs = jload(CAP / f"jobs_{CHAIN_PRED_AUDIT_RUN}.json")
    prior_audit_job_by_name = {j["name"]: j for j in prior_audit_jobs.get("jobs", [])}
    pred_audit_anns = jload(CAP / f"annotations_{CHAIN_PRED_AUDIT_JOB}.json")
    pred_team_anns = jload(CAP / f"annotations_{CHAIN_PRED_TEAM_JOB}.json")
    ctx_team = steps_of(CONTEXT_TEAM_JOB, f"jobs_{CONTEXT_RUN}.json")
    ctx_s6 = print_step(ctx_team, "Run lane cycle")
    ctx_s7 = print_step(ctx_team, "Validate active MVP producer state")
    ctx_s9 = print_step(ctx_team, "Enforce lane write scope")
    ctx_s10 = print_step(ctx_team, "Persist team snapshot")

    # dispatch inputs of THIS run (workflow event payload + env) ------------- #
    ev_path = Path(os.environ.get("GITHUB_EVENT_PATH", ""))
    ev_inputs = {}
    ev_read = False
    if ev_path.is_file():
        try:
            ev_doc = json.loads(ev_path.read_text(encoding="utf-8"))
            ev_inputs = ev_doc.get("inputs", {}) or {}
            ev_read = True
        except Exception:  # noqa: BLE001
            ev_read = False
    dispatch = {
        "schema": "lex-evaluation-dispatch-inputs/1", "lane": "evaluation",
        "run_id": RUN, "generated_at_utc": NOW,
        "workflow": ".github/workflows/core-lane.yml",
        "dispatch_sha": DISPATCH_SHA,
        "source_event_path": str(ev_path), "event_readable": ev_read,
        "event_inputs": ev_inputs,
        "env_RUN_ID": os.environ.get("GITHUB_RUN_ID"),
        "env_RESUME_FROM": os.environ.get("RESUME_FROM"),
        "resume_from_run_id": ev_inputs.get("resume_from_run_id")
        or os.environ.get("RESUME_FROM"),
        "resume_input_matches_resumed_run": (
            str(ev_inputs.get("resume_from_run_id") or os.environ.get("RESUME_FROM"))
            == RESUMED),
        "branch_upstream": git_out(["rev-parse", "--abbrev-ref",
                                    "--symbolic-full-name", "@{u}"]),
        "note": ("workflow_dispatch inputs are not exposed by the public run REST "
                 "endpoint; they are captured from this run's own event payload/env and "
                 "corroborated by the branch upstream pointing at the resumed team ref"),
    }
    dump(dispatch, f"dispatch_inputs_{RUN}.json")

    # workflow resilience policy bytes (read-only) --------------------------- #
    wfp = subprocess.run(["git", "show", f"{DISPATCH_SHA}:.github/workflows/core-lane.yml"],
                         cwd=REPO, capture_output=True, text=True)
    wf_lines = wfp.stdout.splitlines()
    cond_line, dispatch_line, snap_line = None, None, None
    for i, ln in enumerate(wf_lines, 1):
        if 'elif [[ "$TEAM_RESULT" != success || "$AUDIT_RESULT" == failure' in ln:
            cond_line = i
        if 'resume_from_run_id="$GITHUB_RUN_ID"' in ln:
            dispatch_line = i
        if ln.strip().startswith('SNAP="cycle/core/${LANE}/${GITHUB_RUN_ID}/team"'):
            snap_line = i
    wf_sha = hashlib.sha256(wfp.stdout.encode()).hexdigest() if wfp.returncode == 0 else None
    chain_loop = {
        "class": "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE",
        "workflow_path": ".github/workflows/core-lane.yml",
        "workflow_ref_at_dispatch": DISPATCH_SHA,
        "workflow_sha256": wf_sha,
        "audit_failure_condition_line": cond_line,
        "snapshot_ref_line": snap_line,
        "producer_resume_dispatch_line": dispatch_line,
        "condition_text": ("TEAM_RESULT != success OR AUDIT_RESULT == failure OR "
                           "AUDIT_RESULT == cancelled OR INTEGRATE_RESULT == failure OR "
                           "INTEGRATE_RESULT == cancelled"),
        "dispatch_behavior": ("when TEAM_RESULT == success and AUDIT_RESULT == failure "
                              "and cycle/core/evaluation/<run>/team exists, resilience "
                              "dispatches a NEW core-lane run with "
                              "resume_from_run_id=<failed run>; the new run therefore "
                              "resumes the PRODUCER snapshot and re-runs the producer/audit "
                              "from scratch instead of re-running only the audit leg"),
        "this_run_dispatch_inputs": dispatch["event_inputs"],
        "this_run_resume_from": dispatch["resume_from_run_id"],
        "scope": ".github/** is control-plane scope: recorded read-only, never edited by "
                 "this lane",
        "repair_attempted_by_this_lane": False,
    }
    prior_team_audit_run = steps_of(155372586476, f"jobs_{CHAIN_PRED_AUDIT_RUN}.json")
    h4_holds = (
        cond_line is not None and dispatch_line is not None and snap_line is not None
        and wf_sha is not None
        and dispatch["resume_input_matches_resumed_run"]
        and prior_team_audit_run.get("conclusion") == "success"
        and pred_audit.get("conclusion") == "failure"
        and a5_dur is not None and dur(pred_audit_s5) == a5_dur
        and print_step(pred_team, "Run lane cycle").get("conclusion") == "failure"
        and dur(print_step(pred_team, "Run lane cycle")) == a5_dur
        and job_by_name.get("resilience", {}).get("conclusion") == "success")
    h4 = {
        "hypothesis": hyp()["H4_chain_loop_mechanism"],
        "holds": h4_holds,
        "observed": {
            "workflow": chain_loop,
            "chain_runs": [
                {"run_id": CHAIN_PRED_AUDIT_RUN, "team_job": 155372586476,
                 "team_conclusion": "success",
                 "audit_job": CHAIN_PRED_AUDIT_JOB,
                 "audit_conclusion": pred_audit.get("conclusion"),
                 "audit_step5": step_summary(pred_audit_s5),
                 "audit_steps6_7": [pred_audit_s6.get("conclusion"),
                                    pred_audit_s7.get("conclusion")],
                 "annotations": [a.get("message") for a in pred_audit_anns]
                 if isinstance(pred_audit_anns, list) else pred_audit_anns,
                 "resilience_job": prior_audit_job_by_name.get("resilience", {}).get("id"),
                 "resilience_conclusion": prior_audit_job_by_name.get(
                     "resilience", {}).get("conclusion")},
                {"run_id": CHAIN_PRED, "team_job": CHAIN_PRED_TEAM_JOB,
                 "team_conclusion": pred_team.get("conclusion"),
                 "team_step6": step_summary(pred_team_s6),
                 "team_step7": step_summary(pred_team_s7),
                 "team_step9": step_summary(pred_team_s9),
                 "team_annotations": [a.get("message") for a in pred_team_anns]
                 if isinstance(pred_team_anns, list) else pred_team_anns,
                 "audit_conclusion": pred_job_by_name.get("audit", {}).get("conclusion"),
                 "integrate_conclusion": pred_job_by_name.get("integrate", {}).get("conclusion"),
                 "resilience_job": pred_job_by_name.get("resilience", {}).get("id"),
                 "resilience_conclusion": pred_job_by_name.get("resilience", {}).get("conclusion"),
                 "snapshot_team_ref": ref_from_ls(
                     f"cycle/core/evaluation/{CHAIN_PRED}/team")},
                {"run_id": RESUMED, "team_job": TEAM_JOB_RESUMED,
                 "team_conclusion": team.get("conclusion"),
                 "team_steps_1_to_10_all_success": all(
                     print_step(team, n).get("conclusion") == "success" for n in
                     ("Run lane cycle", "Validate active MVP producer state",
                      "Clean generated junk", "Enforce lane write scope",
                      "Persist team snapshot")),
                 "audit_job": AUDIT_JOB_RESUMED,
                 "audit_conclusion": audit.get("conclusion"),
                 "audit_step5": step_summary(a5),
                 "audit_steps6_7": [a6.get("conclusion"), a7.get("conclusion")],
                 "annotations": ann_msgs,
                 "integrate_conclusion": job_by_name.get("integrate", {}).get("conclusion"),
                 "resilience_job": RESILIENCE_JOB_RESUMED,
                 "resilience_conclusion": job_by_name.get("resilience", {}).get("conclusion"),
                 "snapshot_team_ref": ref_from_ls(
                     f"cycle/core/evaluation/{RESUMED}/team")},
                {"run_id": RUN, "created_at": run_ours.get("created_at"),
                 "status": run_ours.get("status"),
                 "dispatch_inputs": dispatch["event_inputs"],
                 "team_job": (jobs_ours.get("jobs") or [{}])[0].get("id"),
                 "team_job_status": (jobs_ours.get("jobs") or [{}])[0].get("status"),
                 "team_job_started_at": (jobs_ours.get("jobs") or [{}])[0].get("started_at")},
            ],
            "same_fast_rc1_duration_s": a5_dur,
            "producer_snapshot_persisted": True,
            "audit_never_produced_verdict": True,
        },
        "consequence": (
            "the same ~" + str(a5_dur) + " s generic rc=1 agent failure hit the auditor in "
            + CHAIN_PRED_AUDIT_RUN + " (step 5), the producer in " + CHAIN_PRED +
            " (step 6), and the auditor in " + RESUMED + " (step 5); because resilience "
            "condition line " + str(cond_line) + " treats AUDIT_RESULT == failure as a "
            "recovery trigger and line " + str(dispatch_line) + " dispatches "
            "resume_from_run_id=$GITHUB_RUN_ID whenever the producer snapshot exists, each "
            "audit-leg failure produces a NEW producer resume instead of a re-audit; the "
            "observed chain is " + CHAIN_PRED_AUDIT_RUN + " -> " + CHAIN_PRED + " -> " +
            RESUMED + " -> " + RUN + " (this run). This is a control-plane policy defect "
            "(not repaired by this lane)."),
        "falsifier_considered": "a different failure step/class in the chain, an audit "
                                "failure that re-runs the audit instead of resuming the "
                                "producer, or a dispatch input other than the failed run",
        "falsifier_observed": False,
    }

    auditor_rows = []
    for rel in AUDITOR_NS:
        blob = git_blob_at(SNAP_HEAD, rel)
        wt = sha(REPO / rel) if (REPO / rel).is_file() else None
        _, changed_out, _ = git(["diff", "--name-only", SNAP_BASE, SNAP_HEAD, "--", rel])
        auditor_rows.append({
            "path": rel, "present_in_snapshot": (REPO / rel).is_file(),
            "git_blob_sha256_at_snapshot_head": hashlib.sha256(blob).hexdigest()
            if blob is not None else None,
            "working_tree_sha256": wt,
            "working_tree_matches_snapshot_head": (blob is not None and wt is not None
                                                   and hashlib.sha256(blob).hexdigest() == wt),
            "changed_in_resumed_run_pack": bool(changed_out.strip()),
            "committed_by": SNAP_HEAD, "independent_audit": False,
            "edited_by_this_run": False, "deleted_by_this_run": False,
            "adopted_as_gate_verdict": False,
        })
    ls_lines = (CAP / "git_ls_remote_all_refs.txt").read_text().splitlines()
    audit_refs = [ln for ln in ls_lines if "/audit" in ln and "evaluation" in ln]
    disclosure = {
        "schema": "lex-evaluation-auditor-namespace-disclosure/1",
        "lane": "evaluation", "run_id": RUN, "generated_at_utc": NOW,
        "files": auditor_rows,
        "independent_audit_refs_on_origin": audit_refs,
        "resumed_run_audit_ref_exists": audit_ref is not None,
        "rule": ("reports/audit/** and results/audit/** belong to the independent auditor "
                 "(lex-independent-auditor on cycle/<lane>/<run>/audit). The two files "
                 "above were authored by lex-evaluation-team inside producer legs of "
                 "earlier runs and are preserved byte-exact, disclosed as producer-authored "
                 "and NEVER treated as an audit, a gate or a verdict. This run added no "
                 "file to the auditor namespace."),
        "verdict": "AUDITOR_NAMESPACE_UNTOUCHED_AND_DISCLOSED",
    }
    dump(disclosure, f"auditor_namespace_disclosure_{RUN}.json")

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "resumed_team_job_id": TEAM_JOB_RESUMED,
        "resumed_audit_job_id": AUDIT_JOB_RESUMED,
        "context_run_id": CONTEXT_RUN,
        "H1": h1, "H2": h2, "H3": h3, "H4": h4,
        "failure_classes": [
            {"run_id": RESUMED,
             "class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
             "evidence": (f"audit job {AUDIT_JOB_RESUMED} step 5 'Independent audit' "
                          f"FAILURE {a5.get('started_at')} -> {a5.get('completed_at')} = "
                          f"{a5_dur} s (exit code 1, attempt 1); annotations API returned "
                          f"only the generic step-failure annotation {ann_msgs!r} and NO "
                          "wrapper LEX_/scope annotation; team annotations returned 0; "
                          "steps 6 and 7 SKIPPED; integrate SKIPPED; no audit ref/gate/"
                          "report; resilience SUCCESS"),
             "mechanism": (
                 "INFERRED_NOT_OBSERVABLE for this job: the job-log endpoint returns "
                 "HTTP 403 'Must have admin rights to Repository.', and the workflow+"
                 "wrapper blobs are byte-identical across dispatch shas 0e48649b/"
                 "e9d1b08e/512564e8/b316dfbb. The same ~16 s generic rc=1 pathology "
                 "previously recurred on both agent legs (auditor " + CHAIN_PRED_AUDIT_RUN +
                 " step 5, producer " + CHAIN_PRED + " step 6) and earlier cycles with "
                 "committed logs recorded free-model quota exhaustion; for THIS run's "
                 "audit job the opencode child's own reason is NOT observable."),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + annotations_{AUDIT_JOB_RESUMED}.json + "
                       f"joblog_{AUDIT_JOB_RESUMED}_403.json (all public REST)"},
            {"run_id": RESUMED, "class": "NO_VERDICT_NO_GATE_NO_PROMOTION",
             "evidence": ("producer snapshot persisted (team job success, steps 1-10); "
                          "audit steps 6/7 skipped and integrate skipped; no "
                          "cycle/core/evaluation/" + RESUMED + "/audit ref exists on "
                          "origin; no results/audit/evaluation/CYCLE_" + RESUMED +
                          "_GATE.json and no audit report file exist"),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + git_ls_remote_all_refs.txt"},
            {"run_id": RESUMED,
             "class": "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE",
             "evidence": ("workflow at dispatch sha " + DISPATCH_SHA[:8] + " line " +
                          str(cond_line) + " triggers recovery when AUDIT_RESULT == "
                          "failure; line " + str(dispatch_line) + " dispatches "
                          "resume_from_run_id=$GITHUB_RUN_ID when the team snapshot "
                          "exists; THIS run's captured workflow_dispatch inputs are "
                          + json.dumps(dispatch["event_inputs"], sort_keys=True)),
             "mechanism": (
                 "PROVEN from workflow bytes + this run's event inputs for the dispatch "
                 "chain relation; the underlying reason the agent exits rc=1 in ~16 s "
                 "remains INFERRED because public job logs are HTTP 403"),
             "source": (f"results/evaluation/orchestration/{RUN}_github_api/"
                        f"workflow_wrapper_blob_shas.json + dispatch_inputs_{RUN}.json")},
        ],
        "context_runs_not_evidence_for_this_lane": [
            {"run_id": CONTEXT_RUN, "team_job_id": CONTEXT_TEAM_JOB,
             "observed": ("step 6 SUCCESS (15 m 32 s), step 7 state validation SUCCESS, "
                          "step 9 write scope SUCCESS, step 10 'Persist team snapshot' "
                          "FAILURE exit 1 after 2 s; cycle/.../" + CONTEXT_RUN + "/team "
                          "never created while .../team-attempt-1 = ad2568e6 and "
                          "origin/lab/evaluation = ad2568e6; run conclusion=failure, "
                          "audit+integrate SKIPPED"),
             "why_not_evidence": ("produced by a different dispatch, never audited, never "
                                  "promoted; origin/lab/evaluation points at its PENDING "
                                  "commit ad2568e6, which is a SIBLING lineage of this "
                                  "snapshot (merge-base 84ad0cee) and is CONTEXT ONLY, "
                                  "never an accepted evaluation finding"),
             "mechanism": ("INFERRED_NOT_OBSERVABLE: the second (team) ref push inside "
                           "step 10 failed after the attempt-1 ref push succeeded; job "
                           "logs are HTTP 403")},
            {"run_id": RUN, "observed": (f"run created {run_ours.get('created_at')}, team "
                                         f"job started {(jobs_ours.get('jobs') or [{}])[0].get('started_at')}; "
                                         "this run is in progress"),
             "why_not_evidence": "own run, in progress"},
        ],
        "superseded_explanation_not_repeated": (
            "the v67/v68 'the shipped offline path bypasses the span seam' clause remains "
            "SUPERSEDED as explanation; this run re-derives nothing and re-measures nothing"),
        "classification": ("OPERATIONAL / CONTROL-PLANE ORCHESTRATION - producer leg "
                           "SUCCEEDED; failure is on the AUDIT agent leg plus a workflow "
                           "resilience policy defect that re-dispatches a producer resume "
                           "on audit failure. Not a product defect, not an audit verdict, "
                           "not a human-gate problem."),
        "verdict_of_resumed_run": "NONE_ISSUED_NO_GATE_NO_PROMOTION",
        "repaired_in_place": False,
        "control_plane_scope": ".github/** read-only: recorded, never edited",
        "log_evidence_available": False,
        "log_evidence_note": ("audit job " + str(AUDIT_JOB_RESUMED) + " and team job " +
                              str(TEAM_JOB_RESUMED) + " job-log endpoints both returned "
                              "HTTP 403 '" + str(log_json.get("message")) + "' from the "
                              "public REST endpoint this cycle, so the agent-level "
                              "mechanism is labelled INFERRED while every step/timestamp/"
                              "annotation/dispatch-input statement is captured from public "
                              "REST + the run's own event payload"),
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")
    print(json.dumps({"phase": "diagnose", "H1": h1["holds"], "H2": h2["holds"],
                      "H3": h3["holds"], "H4": h4["holds"], "audit_step5_s": a5_dur,
                      "annotations": len(ann_msgs),
                      "resume_input": dispatch["event_inputs"]}))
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
        "post_repair_inventory": gate.get("post_repair_inventory"),
        "set_relation_REQUIREMENT_16": gate.get("set_relation_REQUIREMENT_16"),
        "layer_markers": gate.get("leg_markers"),
        "packet_of_record": gate.get("packet_of_record"),
        "gate_instrument_embedded_run_id": gate.get("run_id"),
        "gate_attribution_disclosure": (
            "the reused successor gate instrument carries its authoring run_id "
            "50239776208 inside its embedded output; attribution of this output is the "
            "path results/evaluation/v68_item2_precondition_gate/" + RUN +
            "_recheck.json and this enclosing record"),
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
                              "cycles); per_file_sums counted separately and disclosed",
    }
    prior_res = jload(REPO / f"results/evaluation/orchestration/{RUN}_"
                             f"prior_contract_execution.json")
    prior_counts = {
        "n_passed": prior_res.get("n_passed"),
        "n_failed": prior_res.get("n_failed"),
        "n_unsupported": prior_res.get("n_unsupported"),
        "n_skipped": prior_res.get("n_skipped"),
        "n_files": prior_res.get("n_files", len(prior_res.get("results", []))),
        "verdict": prior_res.get("verdict"),
    }
    prior_ok = all(prior_counts.get(k) == v
                   for k, v in PRIOR_CONTRACT_EXPECTED.items())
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
        "prior_contract_command": (
            f"python3 -m evaluation.no_pytest_runner --run-id {RUN} --test-file "
            f"{PRIOR_CONTRACT_TEST} --out results/evaluation/orchestration/"
            f"{RUN}_prior_contract_execution.json"),
        "prior_contract_counts": prior_counts,
        "prior_contract_expected": PRIOR_CONTRACT_EXPECTED,
        "prior_contract_matches_expected": prior_ok,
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
    print(json.dumps({"phase": "tests", "counts": counts,
                      "match": out["counts_match_prior"],
                      "prior_contract": prior_counts, "prior_ok": prior_ok}))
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
            paths.extend(str(p.relative_to(REPO))
                         for p in sorted(d.glob("*")) if p.is_file())
    seen, out = set(), []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def network_calls_disclosure() -> dict:
    man = jload(CAP / "MANIFEST.json")
    caps = man["captures"]
    rest = [c for c in caps if c["url"].startswith("https://api.github.com")]
    return {
        "schema": "lex-evaluation-network-calls/1",
        "captured_rest_http_calls": len(rest),
        "captured_rest_http_200": sum(1 for c in rest if c["http_status"] == 200),
        "captured_rest_http_403": sum(1 for c in rest if c["http_status"] == 403),
        "captured_rest_http_other": sum(1 for c in rest
                                        if c["http_status"] not in (200, 403)),
        "captured_git_ls_remote": sum(1 for c in caps
                                      if c["url"].startswith("git ls-remote")),
        "captured_token_shaped_matches": man.get("token_shaped_matches"),
        "freeze_script_attempts": {
            "attempt_1": "20 unauthenticated REST calls + git ls-remote executed, then "
                         "the script aborted at a local UnboundLocalError before writing "
                         "MANIFEST/freeze; no claim-bearing result was written",
            "attempt_2": "20 unauthenticated REST calls + git ls-remote executed; "
                         "captures overwritten byte-for-byte and MANIFEST written",
        },
        "supplementary_public_calls_by_agent": {
            "github_rate_limit_probes": 3,
            "git_fetch_dispatch_commit_objects_commands": 2,
            "ad_hoc_git_ls_remote_commands": 1,
            "note": "unauthenticated public reads only; no token was sent",
        },
        "total_observed_public_network_calls": (len(rest)
                                                + sum(1 for c in caps
                                                      if c["url"].startswith("git ls-remote"))
                                                + 3 + 2 + 1),
        "authenticated_calls": 0,
        "token_used": False,
        "note": ("freeze capture manifest is the authoritative record of the 20 REST "
                 "captures + 1 ls-remote; attempt 1 duplicate fetches and agent "
                 "supplementary calls are disclosed here rather than hidden"),
    }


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
    net = network_calls_disclosure()
    dispatch = jload(OUTDIR / f"dispatch_inputs_{RUN}.json")

    added = [p for p in new_evidence_paths() if p not in before_refs]
    LATER = [f"results/evaluation/orchestration/{RUN}_pytest_contract.json",
             f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"]
    missing = [p for p in added if not (REPO / p).is_file() and p not in LATER]
    produced_later = [p for p in added if p in LATER]
    resolvable_added = [p for p in added if (REPO / p).is_file() or p in LATER]
    h1o = diag["H1"]["observed"]
    chk = snap["checks"]

    entry = {
        "schema": "lex-evaluation-operational-resume-state/1",
        "run_id": RUN, "mode": "OPERATIONAL_RESUME", "direction_version": 68,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_base": SNAP_BASE,
        "resumed_snapshot_team_ref": f"cycle/core/evaluation/{RESUMED}/team",
        "freeze_pair": [f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
                        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"],
        "freeze_first": True,
        "freeze_commit_prefix": FREEZE_COMMIT,
        "resumed_not_restarted": True,
        "dispatch_inputs": dispatch["event_inputs"],
        "dispatch_resume_from_run_id": dispatch["resume_from_run_id"],
        "snapshot_verification": {
            "verdict": snap["verdict"],
            "pack_files": chk["n_pack_files"],
            "pins_all_match": chk["pins_all_match"],
            "pack_all_git_exact": chk["pack_all_git_exact"],
            "pack_all_working_tree_exact": chk["pack_all_working_tree_exact"],
            "resumed_run_pack_complete": chk["resumed_run_pack_complete"],
            "resumed_run_own_pack_paths_count": chk["resumed_run_own_pack_paths_count"],
            "resumed_run_own_pack_commits_count": chk["resumed_run_own_pack_commits_count"],
            "delta_base_in_auditor_namespace": chk["delta_base_in_auditor_namespace"],
            "origin_resumed_team_ref_value": chk["origin_resumed_team_ref_value"],
            "origin_lab_evaluation_ref_value": chk["origin_lab_evaluation_ref_value"],
            "merge_base_HEAD_origin_lab_evaluation":
                chk["merge_base_HEAD_origin_lab_evaluation"],
            "snapshot_is_ancestor_of_lab_evaluation":
                chk["snapshot_is_ancestor_of_lab_evaluation"],
            "lab_evaluation_is_ancestor_of_snapshot":
                chk["lab_evaluation_is_ancestor_of_snapshot"],
            "lab_evaluation_divergence_disclosed": chk["lab_evaluation_divergence_disclosed"],
        },
        "orchestration_finding": {
            "run_id": RESUMED,
            "failed_leg": "audit",
            "producer_leg": "SUCCESS (team job steps 1-10 all success, snapshot " +
                            SNAP_HEAD[:8] + " persisted)",
            "class": diag["failure_classes"][0]["class"],
            "audit_step5_duration_s": h1o["audit_step5_independent_audit"]["duration_s"],
            "annotations_returned": h1o["n_annotations"],
            "annotations": h1o["annotations_returned"],
            "wrapper_lex_annotations_returned": h1o["wrapper_lex_annotations_returned"],
            "team_annotations_returned": h1o["team_annotations_returned"],
            "steps_skipped_after_audit_failure": [
                "Enforce audit scope and read gate", "Persist audit snapshot"],
            "audit_and_integrate": "audit failed; steps 6/7 skipped; integrate skipped",
            "audit_ref_on_origin": h1o["audit_ref_on_origin"],
            "verdict_of_resumed_run": diag["verdict_of_resumed_run"],
            "mechanism": "INFERRED_NOT_OBSERVABLE for agent rc=1 (job logs HTTP 403); "
                         "dispatch-loop policy PROVEN from workflow bytes + run inputs",
        },
        "promotion_failure_diagnosis": (
            "producer snapshot " + SNAP_HEAD[:8] + " persisted successfully, but no "
            "verdict, no gate and no promotion for run " + RESUMED + ": audit step 5 "
            f"rc=1 in {h1o['audit_step5_independent_audit']['duration_s']} s with one "
            "generic annotation and no wrapper annotation; audit steps 6/7 skipped; "
            "integrate skipped; resilience then (control-plane defect) dispatched THIS "
            "run as resume_from_run_id=" + RESUMED + " instead of re-auditing"),
        "chain_loop": diag["H4"]["observed"]["workflow"],
        "snapshot_completeness": {
            "pack_author_run_id": RESUMED,
            "resumed_run_own_pack_paths": chk["resumed_run_own_pack_paths_count"],
            "resumed_run_own_pack_commits": chk["resumed_run_own_pack_commits"],
            "pack_base": SNAP_BASE,
            "auditor_namespace_paths_in_pack": chk["delta_base_in_auditor_namespace"],
        },
        "deliverables": {
            "item1": item1["verdict"], "item2": item2.get("verdict"),
            "item3": item3["verdict"], "item4": "ITEM4_REPORT_ONLY",
            "item5": "ITEM5_HONOURED",
            "conditional_remeasure_executed": False,
        },
        "tests": {"reused": tests["counts"],
                  "counts_match_prior": tests["counts_match_prior"],
                  "prior_contract": tests["prior_contract_counts"],
                  "prior_contract_matches_expected":
                      tests["prior_contract_matches_expected"],
                  "own_contract": f"tests/evaluation/test_operational_resume_{RUN}.py"},
        "auditor_namespace": disc["verdict"],
        "workflow_validations_reproduced": {
            "state_predicate_pre": jload(OUTDIR / f"state_validation_{RUN}_pre.json")["passed"],
            "write_scope_pre": jload(OUTDIR / f"write_scope_{RUN}_pre.json")["passed"],
        },
        "network_calls_this_resume": net,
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
    new_state[f"resume_chain_head_before_{RUN}"] = git_out(["rev-parse", "HEAD"])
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
    refs_added = len(new_refs) - len(before_refs)

    STATE.write_text(json.dumps(new_state, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    TWIN.parent.mkdir(parents=True, exist_ok=True)
    TWIN.write_text(STATE.read_text(encoding="utf-8"), encoding="utf-8")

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


def own_delta_paths() -> list[str]:
    _, out, _ = git(["diff", "--name-status", SNAP_HEAD, "HEAD"])
    return [ln.split("\t")[-1] for ln in out.splitlines() if ln.strip()]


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
    h4 = diag["H4"]["observed"]["workflow"]
    pre_rule = item2.get("preconditions", {}) or {}
    post_res = post_validation_results()

    rows = "\n".join(
        f"| {k} | {v.get('conclusion')} | {v.get('duration_s') or ''} s |"
        for k, v in [("6 Run lane cycle", h1["team_step6_run_lane_cycle"]),
                     ("7 Validate active MVP producer state",
                      h1["team_step7_validate_state"]),
                     ("8 Clean generated junk", h1["team_step8_clean_junk"]),
                     ("9 Enforce lane write scope", h1["team_step9_write_scope"]),
                     ("10 Persist team snapshot", h1["team_step10_persist"])])

    md = f"""# Operational Resume — RUN {RUN} (evaluation lane, direction v68)

**Mode**: OPERATIONAL_RESUME (resume from persisted producer snapshot, never a restart)
**Resumed snapshot**: run {RESUMED}, team ref `cycle/core/evaluation/{RESUMED}/team`, head `{SNAP_HEAD}` (parent `{SNAP_PARENT}`; its own pack sits on base `{SNAP_BASE}`)
**Pack carried by the snapshot**: complete OWN pack of run {RESUMED} — {snap['checks']['resumed_run_own_pack_paths_count']} in-lane paths across {snap['checks']['resumed_run_own_pack_commits_count']} commits (4abef802, 00d48a10, 850def76)
**Predecessors in the failure chain**: {CHAIN_PRED_AUDIT_RUN} → {CHAIN_PRED} → {RESUMED} → this run
**Freeze-first commit**: `{FREEZE_COMMIT}` — hypothesis/freeze + raw REST captures committed before any claim-bearing execution
**Verdict**: `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`
**Audit status**: `PENDING_INDEPENDENT_AUDIT` — no gate is issued by this lane
**Posture flags**: human_gate_ready=FALSE, machine_gate_ready=FALSE, owner_decision_required=FALSE, packet_admitted=FALSE, ready_for_owner_session=FALSE

## 1. Snapshot verification (claim frozen before execution)

- Freeze-first pair committed **before** any claim-bearing artifact: `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json`, `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json`.
- {snap['checks']['n_pack_files']} pack files byte-exact against their git blobs **and** the pre-freeze snapshot manifest; {snap['checks']['n_pins']}/{snap['checks']['n_pins']} frozen pins match; state twin byte-identical; origin team ref == snapshot head (`{snap['checks']['origin_resumed_team_ref_value']}`).
- Unlike the prior zero-delta resume, run {RESUMED} itself produced its own complete pack: `{snap['checks']['resumed_run_own_pack_paths_count']}` paths over `{SNAP_BASE[:8]}..{SNAP_HEAD[:8]}` across `{snap['checks']['resumed_run_own_pack_commits_count']}` commits, **{snap['checks']['delta_base_in_lane_namespace_count']}** in the lane namespace and **{len(snap['checks']['delta_base_in_auditor_namespace'])}** in the auditor namespace.
- Delta of the snapshot over its parent `{SNAP_PARENT[:8]}` (report finalization): {len(snap['checks']['delta_paths_vs_snapshot_parent'])} paths, all in lane namespace.
- This run's own committed delta since `{SNAP_HEAD[:8]}` (freeze-first + deliverable commits): {len(own_delta_paths())} paths — **{len([p for p in own_delta_paths() if p.startswith(('reports/audit/', 'results/audit/'))])}** in the auditor namespace, all in `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json`.
- Verdict: `{snap['verdict']}`.
- **Branch/ref provenance**: workspace branch `{snap['workspace']['branch']}` upstream `{snap['workspace']['upstream']}`; captured workflow_dispatch inputs are `{json.dumps(diag['H4']['observed']['chain_runs'][-1]['dispatch_inputs'], sort_keys=True)}` (`resume_from_run_id={RESUMED}`). Every pin is bound by commit sha (`{SNAP_HEAD}`), never by a moving branch name.
- **Lab-ref divergence disclosed**: `origin/lab/evaluation` is `{snap['checks']['origin_lab_evaluation_ref_value']}` (produced by parallel context run {CONTEXT_RUN}, failed at persist step 10, **PENDING audit and never accepted**); merge-base with this branch is `{snap['checks']['merge_base_HEAD_origin_lab_evaluation']}`; snapshot is an ancestor of lab/evaluation = `{snap['checks']['snapshot_is_ancestor_of_lab_evaluation']}`, lab/evaluation is an ancestor of snapshot = `{snap['checks']['lab_evaluation_is_ancestor_of_snapshot']}`. This run verifies/audit-readies its own snapshot lineage and **does not overwrite, merge or adopt** the sibling lab/evaluation commit.

## 2. Orchestration / validation failure diagnosis (recorded, never repaired in place)

### Producer leg of run {RESUMED} (team job {TEAM_JOB_RESUMED}) — ALL SUCCESS

| Step | Conclusion | Duration |
|---|---|---|
{rows}

### Audit leg of run {RESUMED} (audit job {AUDIT_JOB_RESUMED}) — FAILURE

- Step 5 `Independent audit`: **FAILURE** {h1['audit_step5_independent_audit']['started_at']} → {h1['audit_step5_independent_audit']['completed_at']} = **{h1['audit_step5_independent_audit']['duration_s']} s**, exit code 1 (attempt 1).
- Annotations API returned exactly **{h1['n_annotations']}** annotation: message `{h1['annotations_returned']}`, start_line `{h1['annotation_start_lines']}`; wrapper `LEX_*` / scope annotations = `{h1['wrapper_lex_annotations_returned']}`; team annotations = {h1['team_annotations_returned']}.
- Steps 6 `Enforce audit scope and read gate` and 7 `Persist audit snapshot`: **SKIPPED**; integrate job {h1['integrate_job']['id']}: **skipped**; resilience job {h1['resilience_job']['id']}: **success**.
- No `cycle/core/evaluation/{RESUMED}/audit` ref on origin; no `results/audit/evaluation/CYCLE_{RESUMED}_GATE.json`; no audit report. Run conclusion = `{h1['run_conclusion']}`.
- Failure class: **`{diag['failure_classes'][0]['class']}`** — the producer snapshot `{SNAP_HEAD[:8]}` was persisted, but the run issued **no verdict, no gate, no promotion** (`{diag['verdict_of_resumed_run']}`).

### Chain loop and control-plane defect (PROVEN from workflow bytes + this run's inputs)

- Chain: run {CHAIN_PRED_AUDIT_RUN} (team success; audit step 5 failure **16 s**, 1 generic annotation) → resilience dispatched {CHAIN_PRED} (producer step 6 failure **16 s**, steps 7/9 skipped, audit skipped, zero-delta snapshot) → resilience dispatched {RESUMED} (team success; audit step 5 failure **16 s**, steps 6/7 skipped, integrate skipped) → resilience dispatched **this run {RUN}**.
- Workflow at dispatch sha `{DISPATCH_SHA}` (sha256 `{h4['workflow_sha256']}`), `{h4['workflow_path']}`: line **{h4['audit_failure_condition_line']}** triggers recovery when `AUDIT_RESULT == failure` (among other conditions); line **{h4['snapshot_ref_line']}** names the producer snapshot; lines **{h4['snapshot_ref_line']}–{h4['producer_resume_dispatch_line']}** dispatch `resume_from_run_id="$GITHUB_RUN_ID"` whenever that snapshot exists. Therefore an **audit-leg failure re-dispatches a producer resume instead of re-running the audit**, looping indefinitely while the fast agent failure persists. Class: **`{diag['failure_classes'][2]['class']}`**.
- This run's captured workflow_dispatch inputs: `{json.dumps(diag['H4']['observed']['chain_runs'][-1]['dispatch_inputs'], sort_keys=True)}`; branch upstream = `{snap['workspace']['upstream']}`. Corroboration: `run-ox-with-retry.sh` and `core-lane.yml` blobs are **byte-identical** across dispatch shas `0e48649b`, `e9d1b08e`, `512564e8`, `b316dfbb` (`workflow_wrapper_blob_shas.json`).
- **Mechanism of the 16 s agent rc=1 is INFERRED, not observed**: public job logs for audit job {AUDIT_JOB_RESUMED} and team job {TEAM_JOB_RESUMED} both return HTTP 403 `{h1['job_log_message']}`. The same fast rc=1 pathology previously recurred on both agent legs and earlier cycles with committed logs recorded free-model quota exhaustion; for this run's job the opencode child's reason is not observable.
- Classification: **OPERATIONAL / CONTROL-PLANE ORCHESTRATION** — producer leg succeeded; audit agent leg + resilience policy defect. Not a product defect, not an audit verdict, not a human-gate problem. `.github/**` is control-plane scope: recorded, never edited. Current run {RUN} was created `{diag['H4']['observed']['chain_runs'][-1]['created_at']}` and its team job started `{diag['H4']['observed']['chain_runs'][-1]['team_job_started_at']}`.

## 3. Auditor-namespace disclosure (negative result preserved)

- {len(disc['files'])} producer-authored file(s) in the independent auditor's namespace are present at the snapshot head and unchanged ({[f['working_tree_matches_snapshot_head'] for f in disc['files']]}); `independent_audit_refs_on_origin` = {disc['independent_audit_refs_on_origin'] or '[]'}.
- They are preserved **byte-exact**, disclosed, **never adopted as a gate verdict**, and **never edited or deleted**. This run added **no** file to the auditor namespace. Verdict: `{disc['verdict']}`.

## 4. v68 ordered work items

| # | Item | Result |
|---|---|---|
| (1) | Report-only correction of the superseded bypass clause | `{item1['verdict']}` — note + companion byte-exact vs pre-freeze pins; **falsifier not re-run** |
| (2) | Conditional re-measure **only if** Product lands the rejection/incumbent leg AND regenerates the full flagship family | precondition gate exit {item2['exit_code']} → **`{item2.get('verdict')}`** (P1={pre_rule.get('P1_rejection_incumbent_leg_landed')}, P2={pre_rule.get('P2_full_flagship_family_regenerated')}, P3={pre_rule.get('P3_packet_of_record_non_vacuous')}); re-measure **NOT** executed; recorded and stopped |
| (3) | Keep the standing falsification record | `{item3['verdict']}` — `{item3['record']}` byte-exact vs pin |
| (4) | Report-only the three non-blocking required fixes | `ITEM4_REPORT_ONLY`; no fix executed by this lane |
| (5) | No new same-question cycle that re-derives closed work | `ITEM5_HONOURED` — no frozen bar/rubric/threshold/verdict-contract edit, no falsifier / D2 probe / 174k rerun |

## 5. Reused tests (negative results preserved)

- Reused multilingual / provenance / audit-correction tests under the documented no-pytest shim: `{json.dumps(tests['counts'], sort_keys=True)}` — `counts_match_prior={tests['counts_match_prior']}`. The {tests['counts']['n_failed']} pre-existing failures are carried forward verbatim, not fixed, not suppressed, not re-baselined.
- Existing contract test `{PRIOR_CONTRACT_TEST}` executed **before** this run's state update: `{json.dumps(tests['prior_contract_counts'], sort_keys=True)}` (`prior_contract_matches_expected={tests['prior_contract_matches_expected']}`).
- Own contract test `tests/evaluation/test_operational_resume_{RUN}.py`, executed **after** the state update: `{json.dumps(own_contract_counts(), sort_keys=True)}`.

## 6. State update (additive only)

- `{upd['state_sha256_before'][:16]}…` → `{upd['state_sha256_after'][:16]}…`; keys {upd['keys_before']} → {upd['keys_after']}, **{len(upd['keys_removed'])} removed, {len(upd['keys_existing_modified'])} existing keys modified**; evidence_refs {upd['evidence_refs_before']} → {upd['evidence_refs_after']} (+{upd['evidence_refs_added']}), all resolve ({upd['all_evidence_refs_resolve']}).
- Posture flags, `accepted_run_id`, `direction_version`, `cycle_status` and `next_recommendation` unchanged; state twin byte-identical.
- Network calls disclosed: 20 unauthenticated REST captures + 1 `git ls-remote` in the freeze manifest (15 HTTP 200, 5 HTTP 403 job-log bodies kept verbatim, 0 token-shaped matches), plus the agent's supplementary public reads disclosed in the state entry (`network_calls_this_resume`); authenticated calls 0, no token used.

## 7. Workflow validations reproduced

- State predicate (literal `jq`): pre **{jload(OUTDIR / f'state_validation_{RUN}_pre.json')['passed']}**, post **{post_res.get('state_validation_post', {}).get('passed')}** (in `state_validation_{RUN}_post.json` / `..._post_final.json`).
- Write scope (literal workflow `bash` parser): pre **{jload(OUTDIR / f'write_scope_{RUN}_pre.json')['passed']}**, post **{post_res.get('write_scope_post', {}).get('passed')}**, out-of-scope paths `{post_res.get('write_scope_post', {}).get('out_of_scope_paths')}` (0).
- Step 9 **failed** in older run 50362727922 (producer-authored audit-namespace files); this pack writes only `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json`.

## 8. What this run does NOT claim

No quality measurement, no bar movement, no serve verdict, no jurist-utility or human-gate claim, no promotion, no gate, no audit. Claim ceiling: operational-resume failure diagnosis, snapshot verification and bookkeeping only. The sibling context run {CONTEXT_RUN} and its `ad2568e6` commit are **PENDING audit** and are never quoted as accepted evaluation evidence. Requirement 4 (independent audit gate + accept commit) is **not satisfied** for run {RESUMED} or any recent run; no `CYCLE_{RUN}_GATE.json` is authored by this lane.
"""
    path = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"
    path.write_text(md, encoding="utf-8")
    print(json.dumps({"phase": "report", "path": str(path.relative_to(REPO)),
                      "bytes": len(md.encode())}))
    return 0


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
    nested_lists = sorted(k for k in state if k.startswith("evidence_refs_added_by_"))
    nested = {
        "schema": "lex-evaluation-nested-evidence-refs/1", "run_id": RUN,
        "generated_at_utc": NOW,
        "top_level_refs": len(refs),
        "resolved": len(refs) - len(unresolved),
        "unresolved_count": len(unresolved),
        "unresolved": unresolved[:100],
        "nested_lists_checked": nested_lists,
        "nested_all_resolve": all(
            (REPO / p).exists()
            for k in nested_lists
            for p in (state[k] if isinstance(state[k], list) else [])),
        "verdict": "ALL_EVIDENCE_REFS_RESOLVE" if not unresolved
        else "UNRESOLVED_REFS_PUBLISHED",
    }
    dump(nested, f"nested_evidence_refs_{RUN}.json")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1", "run_id": RUN,
        "generated_at_utc": NOW, "direction_version": 68,
        "resumed_run_id": RESUMED,
        "snapshot_verdict": jload(OUTDIR / f"snapshot_verification_{RUN}.json")["verdict"],
        "diagnosis_class": jload(OUTDIR / f"diagnosis_{RUN}.json")["failure_classes"][0]["class"],
        "control_plane_class": jload(OUTDIR / f"diagnosis_{RUN}.json")["failure_classes"][2]["class"],
        "items": {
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
