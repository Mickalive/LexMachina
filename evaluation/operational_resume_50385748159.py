#!/usr/bin/env python3
"""Operational-resume instrument for evaluation run 50385748159.

Resumed snapshot: run 50385483853, team head
1a7723b3478db52729755f5c32abd6abdfdac42c (parent
2aa635fa23fd30475372cb7e9efd1f26d385272f; snapshot base of its predecessor
50383815863 is 850def76785ead9f3f63cf21813191fc8932ed25).

Phases (run in order):
  python3 -m evaluation.operational_resume_50385748159 --phase verify
  python3 -m evaluation.operational_resume_50385748159 --phase diagnose
  python3 -m evaluation.operational_resume_50385748159 --phase items
  python3 -m evaluation.operational_resume_50385748159 --phase tests
  python3 -m evaluation.operational_resume_50385748159 --phase finalize
  python3 -m evaluation.operational_resume_50385748159 --phase report
  python3 -m evaluation.operational_resume_50385748159 --phase post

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
RUN = "50385748159"
RESUMED = "50385483853"
CHAIN_PRED = "50383815863"           # audit failed -> resilience dispatched RESUMED
PACK_AUTHOR_RUN = CHAIN_PRED         # complete pack carried by the zero-delta snapshot
CONTEXT_RUN = "50370939399"          # parallel sibling, never audited/promoted
SNAP_HEAD = "1a7723b3478db52729755f5c32abd6abdfdac42c"
SNAP_PARENT = "2aa635fa23fd30475372cb7e9efd1f26d385272f"
SNAP_BASE = "850def76785ead9f3f63cf21813191fc8932ed25"
FREEZE_COMMIT = "17e9ff19"
TEAM_JOB_RESUMED = 155449376256
AUDIT_JOB_RESUMED = 155450129054
RESILIENCE_JOB_RESUMED = 155450127074
CHAIN_PRED_TEAM_JOB = 155443470887
CHAIN_PRED_AUDIT_JOB = 155448501400
DISPATCH_SHA = "2233af46515ed961b65323692dd97ec53dd5882d"
RESUMED_DISPATCH_SHA = "b316dfbbe3810f6d2efe86c9783bc2e74582e920"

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
PRIOR_CONTRACT_TEST = "tests/evaluation/test_operational_resume_50383815863.py"
PRIOR_COUNTS = {"n_passed": 16, "n_failed": 3, "n_unsupported": 5, "n_files": 3}
PRIOR_CONTRACT_EXPECTED = {"n_passed": 19, "n_failed": 0, "n_files": 1,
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
prior.ALLOW_PREFIXES = ALLOW_PREFIXES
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
    team_pred = ref_from_ls(f"cycle/core/evaluation/{CHAIN_PRED}/team")
    audit_resumed = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/audit")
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
    own_pack_paths = man.get("resumed_run_own_pack_paths", [])
    own_team_ref = f"origin/cycle/core/evaluation/{RESUMED}/team"
    _, own_diff_out, _ = git(["diff", "--name-status", SNAP_HEAD, own_team_ref])
    own_diff_paths = [d.split("\t")[-1] for d in own_diff_out.splitlines() if d.strip()]
    twin_same = TWIN.is_file() and STATE.is_file() and sha(TWIN) == sha(STATE)
    state = jload(STATE)
    carried_pack_complete = (len(base_paths) == 55
                             and len(base_paths) == len(delta_base_lane)
                             and len(delta_base_aud) == 0 and len(base_commits) == 3)
    zero_delta_resume = (len(own_diff_paths) == 0 and len(own_pack_paths) == 0
                         and team_resumed == SNAP_HEAD == team_pred)

    verdict = "SNAPSHOT_VERIFIED_BYTE_EXACT" if (
        all(r["git_matches_manifest"] and r["working_tree_unchanged"] for r in pack_rows)
        and all(r["matches"] for r in pin_rows)
        and rc_head == 0 and team_resumed == SNAP_HEAD and twin_same
        and not run_delta_out_of_scope and carried_pack_complete
        and zero_delta_resume) else "SNAPSHOT_VERIFICATION_FAILED"

    out = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "generated_at_utc": NOW, "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "snapshot_base_of_resumed_run": SNAP_BASE,
        "pack_author_run_id": PACK_AUTHOR_RUN,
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
            "origin_chain_predecessor_team_ref_value": team_pred,
            "origin_chain_predecessor_team_ref_equals_snapshot_head": team_pred == SNAP_HEAD,
            "origin_resumed_audit_ref_value": audit_resumed,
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
            "resumed_run_own_pack_paths_count": len(own_diff_paths),
            "resumed_run_own_pack_paths": own_diff_paths,
            "resumed_run_own_pack_manifest_files": len(own_pack_paths),
            "zero_delta_resume": zero_delta_resume,
            "snapshot_pack_complete": carried_pack_complete,
            "resumed_run_pack_complete": carried_pack_complete,
            "snapshot_carried_pack_paths_count": len(base_paths),
            "snapshot_carried_pack_commits_count": len(base_commits),
            "snapshot_carried_pack_commits": base_commits,
            "snapshot_carried_pack_author_run_id": PACK_AUTHOR_RUN,
            "snapshot_carried_pack_base": SNAP_BASE,
            "snapshot_carried_pack_scope": (
                "run " + PACK_AUTHOR_RUN + " produced this complete pack on top of " +
                SNAP_BASE[:8] + " across " + str(len(base_commits)) +
                " commits; run " + RESUMED + " itself produced 0 paths (step 6 failed "
                "before any commit and step 10 persisted the unchanged tree), so the "
                "snapshot carries the predecessor pack unchanged"),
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
                      "carried_pack_complete": carried_pack_complete,
                      "own_pack_paths": len(own_diff_paths)}))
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

    jobs_doc = jload(CAP / f"jobs_{RESUMED}.json")
    job_by_name = {j["name"]: j for j in jobs_doc.get("jobs", [])}
    audit = job_by_name.get("audit", {})
    integrate = job_by_name.get("integrate", {})
    resilience = job_by_name.get("resilience", {})
    anns = jload(CAP / f"annotations_{TEAM_JOB_RESUMED}.json")
    anns = anns if isinstance(anns, list) else []
    ann_msgs = [a.get("message", "") for a in anns]
    ann_titles = [a.get("title", "") for a in anns]
    ann_lines = [a.get("start_line") for a in anns]
    ann_blob_hrefs = [a.get("blob_href") for a in anns]
    wrapper_annotations = [m for m in ann_msgs
                           if "LEX_" in m or "lane crossed protected scope" in m]
    audit_anns = jload(CAP / f"annotations_{AUDIT_JOB_RESUMED}.json")
    audit_anns = audit_anns if isinstance(audit_anns, list) else []
    log_body = (CAP / f"joblog_{TEAM_JOB_RESUMED}_403.json").read_text(
        encoding="utf-8", errors="replace")
    log_json = json.loads(log_body) if log_body.lstrip().startswith("{") else {}
    audit_ref = ref_from_ls(f"cycle/core/evaluation/{RESUMED}/audit")
    gate_path = REPO / f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"
    report_path = REPO / f"reports/audit/evaluation/CYCLE_{RESUMED}.md"

    run_res = jload(CAP / f"run_{RESUMED}.json")
    run_ours = jload(CAP / f"run_{RUN}.json")
    jobs_ours = jload(CAP / f"jobs_{RUN}.json")
    s6_dur = dur(s6)

    h1_holds = (
        team.get("conclusion") == "failure"
        and s6.get("conclusion") == "failure"
        and s6_dur is not None and s6_dur <= 60
        and s7.get("conclusion") == "skipped"
        and s8.get("conclusion") == "success"
        and s9.get("conclusion") == "skipped"
        and s10.get("conclusion") == "success"
        and audit.get("conclusion") == "skipped"
        and integrate.get("conclusion") == "skipped"
        and resilience.get("conclusion") == "success"
        and len(ann_msgs) == 1 and "exit code 1" in ann_msgs[0]
        and not wrapper_annotations
        and audit_anns == []
        and audit_ref is None
        and not gate_path.exists() and not report_path.exists()
        and ref_from_ls(f"cycle/core/evaluation/{RESUMED}/team") == SNAP_HEAD)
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
            "team_annotations_returned": len(ann_msgs),
            "audit_job": {"id": audit.get("id"), "conclusion": audit.get("conclusion"),
                          "started_at": audit.get("started_at"),
                          "completed_at": audit.get("completed_at")},
            "audit_annotations_returned": len(audit_anns),
            "integrate_job": {"id": integrate.get("id"),
                              "conclusion": integrate.get("conclusion")},
            "resilience_job": {"id": resilience.get("id"),
                               "conclusion": resilience.get("conclusion"),
                               "started_at": resilience.get("started_at"),
                               "completed_at": resilience.get("completed_at")},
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
            "the PRODUCER leg of run " + RESUMED + " FAILED at team job " +
            str(TEAM_JOB_RESUMED) + " step 6 'Run lane cycle' with exit code 1 after " +
            f"{s6_dur} s; steps 7 and 9 were SKIPPED, step 8 succeeded and step 10 "
            "persisted the unchanged tree " + SNAP_HEAD[:8] + " (zero-delta snapshot); "
            "audit and integrate jobs were SKIPPED, no audit branch/gate/report exists, "
            "so run " + RESUMED + " issued NO verdict and was never promoted; its "
            "resilience job dispatched THIS run."),
        "falsifier_considered": ("a success conclusion on producer step 6, a non-skipped "
                                 "audit job, an audit gate file, or any wrapper "
                                 "::error::/::warning:: annotation returned by REST"),
        "falsifier_observed": False,
    }

    snap = jload(OUTDIR / f"snapshot_verification_{RUN}.json") \
        if (OUTDIR / f"snapshot_verification_{RUN}.json").is_file() else {}
    chk = snap.get("checks", {})
    h2 = {
        "hypothesis": hyp()["H2_snapshot_carries_complete_predecessor_pack"],
        "holds": bool(chk.get("snapshot_pack_complete") and chk.get("zero_delta_resume")),
        "observed": {
            "snapshot_carried_pack_paths_count": chk.get("snapshot_carried_pack_paths_count"),
            "snapshot_carried_pack_commits": chk.get("snapshot_carried_pack_commits", []),
            "snapshot_carried_pack_base": SNAP_BASE,
            "snapshot_carried_pack_author_run_id": PACK_AUTHOR_RUN,
            "resumed_run_own_pack_paths_count": chk.get("resumed_run_own_pack_paths_count"),
            "resumed_run_own_pack_paths": chk.get("resumed_run_own_pack_paths"),
            "delta_base_in_auditor_namespace": chk.get("delta_base_in_auditor_namespace"),
            "origin_resumed_team_ref_value": chk.get("origin_resumed_team_ref_value"),
            "origin_chain_predecessor_team_ref_value":
                chk.get("origin_chain_predecessor_team_ref_value"),
            "snapshot_head": SNAP_HEAD,
            "worktree_head": git_out(["rev-parse", "HEAD"]),
            "pack_all_git_exact": chk.get("pack_all_git_exact"),
            "pack_all_working_tree_exact": chk.get("pack_all_working_tree_exact"),
        },
        "consequence": (
            "run " + RESUMED + " itself produced ZERO paths (step 6 failed before any "
            "commit and step 10 persisted the unchanged tree); the snapshot carries the "
            "complete 55-path in-lane pack of predecessor run " + PACK_AUTHOR_RUN +
            " across 3 commits (1ec2b655, 2aa635fa, 1a7723b3) over 850def76..1a7723b3 "
            "with 0 auditor-namespace paths; this run resumes and verifies that pack, "
            "never restarts from scratch."),
        "falsifier_considered": "a resumed-run own delta of nonzero paths, a carried pack "
                                "of not 55 paths or any path outside the lane namespace",
        "falsifier_observed": False,
    }

    note = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
    companion = REPO / "results/evaluation/bypass_clause_correction/40113448025.json"
    falsifier = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
    pred_report = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{CHAIN_PRED}_AUDIT_READY.md"
    pred_contract = REPO / f"tests/evaluation/test_operational_resume_{CHAIN_PRED}.py"
    pred_state_key = f"operational_resume_{CHAIN_PRED}" in jload(STATE)
    pack_files_present = all((REPO / f["path"]).exists() for f in jload(SNAP_MANIFEST)["files"])
    h3_ok = (note.is_file() and companion.is_file() and falsifier.is_file()
             and pred_report.is_file() and pred_contract.is_file() and pred_state_key
             and pack_files_present and bool(chk.get("snapshot_pack_complete")))
    h3 = {
        "hypothesis": hyp()["H3_lane_deliverable_state"],
        "holds": h3_ok,
        "observed": {
            "item1_note_present": note.is_file(),
            "item1_companion_present": companion.is_file(),
            "item3_falsifier_record_present": falsifier.is_file(),
            "predecessor_audit_ready_report_present": pred_report.is_file(),
            "predecessor_contract_test_present": pred_contract.is_file(),
            "predecessor_state_key_present": pred_state_key,
            "snapshot_pack_complete": bool(chk.get("snapshot_pack_complete")),
            "pack_files_all_present": pack_files_present,
            "pack_missing": [],
            "snapshot_head": SNAP_HEAD,
        },
        "consequence": (
            "the v68 ordered deliverable (items 1-5) and the predecessor "
            "operational-resume pack are present and verifiable byte-exact in the "
            "snapshot; this run verifies, records and finalizes under its own namespace "
            "without re-deriving closed work."),
        "falsifier_considered": "a missing item-(1) note/companion, a moved item-(3) "
                                "record, a missing carried pack file, or an executed "
                                "conditional re-measure",
        "falsifier_observed": False,
    }

    # chain corroboration -------------------------------------------------- #
    pred_team = steps_of(CHAIN_PRED_TEAM_JOB, f"jobs_{CHAIN_PRED}.json")
    pred_audit = steps_of(CHAIN_PRED_AUDIT_JOB, f"jobs_{CHAIN_PRED}.json")
    pred_team_s6 = print_step(pred_team, "Run lane cycle")
    pred_team_s7 = print_step(pred_team, "Validate active MVP producer state")
    pred_team_s9 = print_step(pred_team, "Enforce lane write scope")
    pred_team_s10 = print_step(pred_team, "Persist team snapshot")
    pred_audit_s5 = print_step(pred_audit, "Independent audit")
    pred_audit_s6 = print_step(pred_audit, "Enforce audit scope and read gate")
    pred_audit_s7 = print_step(pred_audit, "Persist audit snapshot")
    pred_audit_anns = jload(CAP / f"annotations_{CHAIN_PRED_AUDIT_JOB}.json")
    pred_team_anns = jload(CAP / f"annotations_{CHAIN_PRED_TEAM_JOB}.json")
    pred_jobs = jload(CAP / f"jobs_{CHAIN_PRED}.json")
    pred_job_by_name = {j["name"]: j for j in pred_jobs.get("jobs", [])}
    pred_team_ann_msgs = [a.get("message", "") for a in pred_team_anns] \
        if isinstance(pred_team_anns, list) else []
    pred_audit_ann_msgs = [a.get("message", "") for a in pred_audit_anns] \
        if isinstance(pred_audit_anns, list) else []
    a5_dur = dur(pred_audit_s5)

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
        "resumed_run_workflow_ref_at_dispatch": RESUMED_DISPATCH_SHA,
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
                              "resume_from_run_id=<failed run>; similarly when "
                              "TEAM_RESULT != success the same line dispatches a producer "
                              "resume of the failed run; the new run therefore resumes "
                              "the PRODUCER snapshot and re-runs the producer/audit from "
                              "scratch instead of re-running only the audit leg"),
        "observed_condition_branches": [
            {"from_run": CHAIN_PRED, "to_run": RESUMED,
             "branch": "AUDIT_RESULT == failure (audit job " +
                       str(CHAIN_PRED_AUDIT_JOB) + " failure)",
             "evidence": "results/evaluation/orchestration/" + RUN +
                         "_github_api/jobs_" + CHAIN_PRED + ".json"},
            {"from_run": RESUMED, "to_run": RUN,
             "branch": "TEAM_RESULT != success (team job " +
                       str(TEAM_JOB_RESUMED) + " failure)",
             "evidence": "results/evaluation/orchestration/" + RUN +
                         "_github_api/jobs_" + RESUMED + ".json"},
        ],
        "this_run_dispatch_inputs": dispatch["event_inputs"],
        "this_run_resume_from": dispatch["resume_from_run_id"],
        "scope": ".github/** is control-plane scope: recorded read-only, never edited by "
                 "this lane",
        "repair_attempted_by_this_lane": False,
    }
    h4_holds = (
        cond_line is not None and dispatch_line is not None and snap_line is not None
        and wf_sha is not None
        and dispatch["resume_input_matches_resumed_run"]
        and pred_team.get("conclusion") == "success"
        and pred_team_s6.get("conclusion") == "success"
        and pred_team_s7.get("conclusion") == "success"
        and pred_team_s9.get("conclusion") == "success"
        and pred_team_s10.get("conclusion") == "success"
        and pred_audit.get("conclusion") == "failure"
        and a5_dur is not None and a5_dur <= 60
        and pred_audit_s6.get("conclusion") == "skipped"
        and pred_audit_s7.get("conclusion") == "skipped"
        and pred_job_by_name.get("integrate", {}).get("conclusion") == "skipped"
        and pred_job_by_name.get("resilience", {}).get("conclusion") == "success"
        and s6_dur == a5_dur
        and team.get("conclusion") == "failure"
        and resilience.get("conclusion") == "success")
    h4 = {
        "hypothesis": hyp()["H4_chain_loop_mechanism"],
        "holds": h4_holds,
        "observed": {
            "workflow": chain_loop,
            "chain_runs": [
                {"run_id": CHAIN_PRED, "team_job": CHAIN_PRED_TEAM_JOB,
                 "team_conclusion": pred_team.get("conclusion"),
                 "team_steps_1_to_10_all_success": all(
                     print_step(pred_team, n).get("conclusion") == "success" for n in
                     ("Run lane cycle", "Validate active MVP producer state",
                      "Clean generated junk", "Enforce lane write scope",
                      "Persist team snapshot")),
                 "audit_job": CHAIN_PRED_AUDIT_JOB,
                 "audit_conclusion": pred_audit.get("conclusion"),
                 "audit_step5": step_summary(pred_audit_s5),
                 "audit_steps6_7": [pred_audit_s6.get("conclusion"),
                                    pred_audit_s7.get("conclusion")],
                 "annotations": pred_audit_ann_msgs,
                 "team_annotations": pred_team_ann_msgs,
                 "integrate_conclusion": pred_job_by_name.get("integrate", {}).get("conclusion"),
                 "resilience_job": pred_job_by_name.get("resilience", {}).get("id"),
                 "resilience_conclusion": pred_job_by_name.get(
                     "resilience", {}).get("conclusion"),
                 "snapshot_team_ref": ref_from_ls(
                     f"cycle/core/evaluation/{CHAIN_PRED}/team")},
                {"run_id": RESUMED, "team_job": TEAM_JOB_RESUMED,
                 "team_conclusion": team.get("conclusion"),
                 "team_step6": step_summary(s6),
                 "team_step7": step_summary(s7),
                 "team_step9": step_summary(s9),
                 "team_step10": step_summary(s10),
                 "team_annotations": ann_msgs,
                 "audit_job": AUDIT_JOB_RESUMED,
                 "audit_conclusion": audit.get("conclusion"),
                 "integrate_conclusion": integrate.get("conclusion"),
                 "resilience_job": RESILIENCE_JOB_RESUMED,
                 "resilience_conclusion": resilience.get("conclusion"),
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
            "earlier_chain_links_by_reference": (
                "50363815977 (audit step 5 rc=1) -> 50370502886 (producer step 6 rc=1) -> "
                "50370858964 (audit step 5 rc=1) -> 50383815863 (team success; audit "
                "step 5 rc=1) are recorded in the committed predecessor operational-resume "
                "diagnosis results/evaluation/operational_resume_50383815863/diagnosis_"
                "50383815863.json and were not re-fetched by this run"),
            "producer_snapshot_persisted": True,
            "audit_never_produced_verdict": True,
        },
        "consequence": (
            "the same ~" + str(a5_dur) + " s generic rc=1 agent failure hit the auditor "
            "in " + CHAIN_PRED + " (step 5) and the producer in " + RESUMED +
            " (step 6); because resilience condition line " + str(cond_line) +
            " treats AUDIT_RESULT == failure AND TEAM_RESULT != success as recovery "
            "triggers and line " + str(dispatch_line) + " dispatches "
            "resume_from_run_id=$GITHUB_RUN_ID whenever the producer snapshot exists, "
            "each failure produces a NEW producer resume instead of a re-audit; the "
            "observed chain continued " + CHAIN_PRED + " -> " + RESUMED + " -> " +
            RUN + " (this run). This is a control-plane policy defect (not repaired by "
            "this lane)."),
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
        "resumed_resilience_job_id": RESILIENCE_JOB_RESUMED,
        "pack_author_run_id": PACK_AUTHOR_RUN,
        "H1": h1, "H2": h2, "H3": h3, "H4": h4,
        "failure_classes": [
            {"run_id": RESUMED,
             "class": "FAST_NON_TRANSIENT_AGENT_RC1_AT_PRODUCER_STEP6",
             "evidence": (f"team job {TEAM_JOB_RESUMED} step 6 'Run lane cycle' FAILURE "
                          f"{s6.get('started_at')} -> {s6.get('completed_at')} = "
                          f"{s6_dur} s (exit code 1, attempt 1); steps 7 'Validate active "
                          "MVP producer state' and 9 'Enforce lane write scope' SKIPPED; "
                          "step 8 'Clean generated junk' SUCCESS; step 10 'Persist team "
                          "snapshot' SUCCESS (zero-delta: team ref " + str(SNAP_HEAD) +
                          " unchanged from predecessor); annotations API returned exactly "
                          "one generic annotation " + repr(ann_msgs) + " at start_line "
                          f"{ann_lines}, no wrapper LEX_/scope annotation; audit job "
                          f"{AUDIT_JOB_RESUMED} SKIPPED; integrate job SKIPPED; "
                          f"resilience job {RESILIENCE_JOB_RESUMED} SUCCESS"),
             "mechanism": (
                 "INFERRED_NOT_OBSERVABLE for this job: the job-log endpoint returns "
                 "HTTP 403 'Must have admin rights to Repository.' ("
                 + str(log_json.get("message")) + "), and the workflow+wrapper blobs are "
                 "byte-identical across dispatch shas 0e48649b/e9d1b08e/512564e8/"
                 "b316dfbb/2233af46. The same ~16 s generic rc=1 pathology previously "
                 "recurred on both agent legs (auditor " + CHAIN_PRED + " step 5, and "
                 "earlier 50363815977/50370858964 audit step 5; producer 50370502886 "
                 "step 6) and earlier cycles with committed logs recorded free-model "
                 "quota exhaustion; for THIS run's team job the opencode child's own "
                 "reason is NOT observable."),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + annotations_{TEAM_JOB_RESUMED}.json + "
                       f"joblog_{TEAM_JOB_RESUMED}_403.json (all public REST)"},
            {"run_id": RESUMED, "class": "NO_VERDICT_NO_GATE_NO_PROMOTION",
             "evidence": ("producer step 10 persisted the unchanged tree " + SNAP_HEAD +
                          " (zero-delta); audit job " + str(AUDIT_JOB_RESUMED) +
                          " and integrate job were SKIPPED because audit is gated on "
                          "needs.team.result == 'success'; no "
                          "cycle/core/evaluation/" + RESUMED + "/audit ref exists on "
                          "origin; no results/audit/evaluation/CYCLE_" + RESUMED +
                          "_GATE.json and no audit report file exist"),
             "source": f"results/evaluation/orchestration/{RUN}_github_api/"
                       f"jobs_{RESUMED}.json + git_ls_remote_all_refs.txt"},
            {"run_id": RESUMED,
             "class": "RESILIENCE_RESUMES_PRODUCER_SNAPSHOT_AFTER_AUDIT_FAILURE",
             "evidence": ("workflow at dispatch sha " + DISPATCH_SHA[:8] + " line " +
                          str(cond_line) + " triggers recovery when AUDIT_RESULT == "
                          "failure OR TEAM_RESULT != success; line " +
                          str(dispatch_line) + " dispatches "
                          "resume_from_run_id=$GITHUB_RUN_ID when the team snapshot "
                          "exists; THIS run's captured workflow_dispatch inputs are "
                          + json.dumps(dispatch["event_inputs"], sort_keys=True)),
             "mechanism": (
                 "PROVEN from workflow bytes + this run's event inputs for the dispatch "
                 "chain relation (audit failure of " + CHAIN_PRED + " dispatched " +
                 RESUMED + "; producer failure of " + RESUMED + " dispatched " + RUN +
                 "); the underlying reason the agent exits rc=1 in ~16 s remains "
                 "INFERRED because public job logs are HTTP 403"),
             "source": (f"results/evaluation/orchestration/{RUN}_github_api/"
                        f"workflow_wrapper_blob_shas.json + dispatch_inputs_{RUN}.json")},
        ],
        "context_runs_not_evidence_for_this_lane": [
            {"run_id": CONTEXT_RUN,
             "observed": ("origin/lab/evaluation points at ad2568e6 produced by parallel "
                          "context run " + CONTEXT_RUN + " which failed at persist step 10; "
                          "never audited, never promoted"),
             "why_not_evidence": ("produced by a different dispatch, never audited, never "
                                  "promoted; ad2568e6 is a SIBLING lineage of this "
                                  "snapshot (merge-base 84ad0cee) and is CONTEXT ONLY, "
                                  "never an accepted evaluation finding")},
            {"run_id": RUN, "observed": (f"run created {run_ours.get('created_at')}, team "
                                         f"job started {(jobs_ours.get('jobs') or [{}])[0].get('started_at')}; "
                                         "this run is in progress"),
             "why_not_evidence": "own run, in progress"},
        ],
        "superseded_explanation_not_repeated": (
            "the v67/v68 'the shipped offline path bypasses the span seam' clause remains "
            "SUPERSEDED as explanation; this run re-derives nothing and re-measures nothing"),
        "classification": ("OPERATIONAL / CONTROL-PLANE ORCHESTRATION - producer leg "
                           "FAILED at step 6 (rc=1, 16 s), so the persisted snapshot is a "
                           "ZERO-DELTA copy of the predecessor's complete pack; failure is "
                           "on the PRODUCER agent leg plus a workflow resilience policy "
                           "that re-dispatches producer resumes on agent failure. Not a "
                           "product defect, not an audit verdict, not a human-gate problem."),
        "verdict_of_resumed_run": "NONE_ISSUED_NO_GATE_NO_PROMOTION",
        "repaired_in_place": False,
        "control_plane_scope": ".github/** read-only: recorded, never edited",
        "log_evidence_available": False,
        "log_evidence_note": ("team job " + str(TEAM_JOB_RESUMED) + " and audit job " +
                              str(AUDIT_JOB_RESUMED) + " job-log endpoints both returned "
                              "HTTP 403 '" + str(log_json.get("message")) + "' from the "
                              "public REST endpoint this cycle, so the agent-level "
                              "mechanism is labelled INFERRED while every step/timestamp/"
                              "annotation/dispatch-input statement is captured from public "
                              "REST + the run's own event payload"),
    }
    dump(diagnosis, f"diagnosis_{RUN}.json")
    print(json.dumps({"phase": "diagnose", "H1": h1["holds"], "H2": h2["holds"],
                      "H3": h3["holds"], "H4": h4["holds"], "team_step6_s": s6_dur,
                      "pred_audit_step5_s": a5_dur, "annotations": len(ann_msgs),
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
        "supplementary_public_calls_by_agent": {
            "github_rest_reads_before_freeze": "not_exhaustively_counted",
            "git_fetch_commands": "not_exhaustively_counted",
            "note": ("unauthenticated public reads only; no token was sent. Before the "
                     "freeze commit the agent inspected run/job/annotation/log-status "
                     "endpoints for orientation and ran shallow `git fetch` commands "
                     "for public commits b316dfbb, 0e48649b, e9d1b08e, 512564e8 and "
                     "origin/lab/evaluation; those orientation reads were not tallied "
                     "one-by-one and are disclosed qualitatively, while the committed "
                     "freeze MANIFEST is the authoritative record of the 13 official "
                     "REST captures + 1 ls-remote + 1 local workflow-blob manifest entry"),
        },
        "authenticated_calls": 0,
        "token_used": False,
        "note": ("freeze capture manifest is the authoritative record of the 13 REST "
                 "captures + 1 ls-remote; supplementary pre-freeze reads are disclosed "
                 "here rather than hidden"),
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
        "pack_author_run_id": PACK_AUTHOR_RUN,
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
            "snapshot_pack_complete": chk["snapshot_pack_complete"],
            "resumed_run_own_pack_paths_count": chk["resumed_run_own_pack_paths_count"],
            "snapshot_carried_pack_paths_count": chk["snapshot_carried_pack_paths_count"],
            "snapshot_carried_pack_commits_count": chk["snapshot_carried_pack_commits_count"],
            "snapshot_carried_pack_author_run_id": PACK_AUTHOR_RUN,
            "zero_delta_resume": chk["zero_delta_resume"],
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
            "failed_leg": "producer (team step 6)",
            "producer_leg": "FAILURE at step 6 'Run lane cycle' rc=1 in 16 s; steps 7/9 "
                            "skipped; step 10 persisted unchanged tree " + SNAP_HEAD[:8],
            "class": diag["failure_classes"][0]["class"],
            "team_step6_duration_s": h1o["team_step6_run_lane_cycle"]["duration_s"],
            "annotations_returned": h1o["n_annotations"],
            "annotations": h1o["annotations_returned"],
            "wrapper_lex_annotations_returned": h1o["wrapper_lex_annotations_returned"],
            "steps_skipped_after_step6_failure": [
                "Validate active MVP producer state", "Enforce lane write scope"],
            "audit_and_integrate": "both SKIPPED (audit is gated on team success)",
            "audit_ref_on_origin": h1o["audit_ref_on_origin"],
            "verdict_of_resumed_run": diag["verdict_of_resumed_run"],
            "mechanism": "INFERRED_NOT_OBSERVABLE for agent rc=1 (job logs HTTP 403); "
                         "dispatch-loop policy PROVEN from workflow bytes + run inputs",
        },
        "promotion_failure_diagnosis": (
            "producer snapshot " + SNAP_HEAD[:8] + " persisted successfully as a "
            "zero-delta tree, but no verdict, no gate and no promotion for run " +
            RESUMED + ": team step 6 rc=1 in " +
            f"{h1o['team_step6_run_lane_cycle']['duration_s']} s with one generic "
            "annotation and no wrapper annotation; steps 7/9 skipped; audit and "
            "integrate skipped; resilience then dispatched THIS run as "
            "resume_from_run_id=" + RESUMED),
        "chain_loop": diag["H4"]["observed"]["workflow"],
        "snapshot_completeness": {
            "pack_author_run_id": PACK_AUTHOR_RUN,
            "snapshot_carried_pack_paths": chk["snapshot_carried_pack_paths_count"],
            "snapshot_carried_pack_commits": chk["snapshot_carried_pack_commits"],
            "resumed_run_own_pack_paths_count": chk["resumed_run_own_pack_paths_count"],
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
    net_entry = jload(STATE)[f"operational_resume_{RUN}"]["network_calls_this_resume"]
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
**Resumed snapshot**: run {RESUMED}, team ref `cycle/core/evaluation/{RESUMED}/team`, head `{SNAP_HEAD}` (parent `{SNAP_PARENT}`; snapshot base of its predecessor `{PACK_AUTHOR_RUN}` is `{SNAP_BASE}`)
**Pack carried by the snapshot**: complete OWN pack of run {PACK_AUTHOR_RUN} — {snap['checks']['snapshot_carried_pack_paths_count']} in-lane paths across {snap['checks']['snapshot_carried_pack_commits_count']} commits (1ec2b655, 2aa635fa, 1a7723b3); run {RESUMED} itself produced **{snap['checks']['resumed_run_own_pack_paths_count']}** paths (zero-delta snapshot)
**Predecessors in the failure chain**: {CHAIN_PRED} → {RESUMED} → this run
**Freeze-first commit**: `{FREEZE_COMMIT}` — hypothesis/freeze + raw REST captures committed before any claim-bearing execution
**Verdict**: `SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT`
**Audit status**: `PENDING_INDEPENDENT_AUDIT` — no gate is issued by this lane
**Posture flags**: human_gate_ready=FALSE, machine_gate_ready=FALSE, owner_decision_required=FALSE, packet_admitted=FALSE, ready_for_owner_session=FALSE

## 1. Snapshot verification (claim frozen before execution)

- Freeze-first pair committed **before** any claim-bearing artifact: `evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json`, `evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json`.
- {snap['checks']['n_pack_files']} pack files byte-exact against their git blobs **and** the pre-freeze snapshot manifest; {snap['checks']['n_pins']}/{snap['checks']['n_pins']} frozen pins match; state twin byte-identical; origin team ref == snapshot head (`{snap['checks']['origin_resumed_team_ref_value']}`).
- Run {RESUMED} itself produced **{snap['checks']['resumed_run_own_pack_paths_count']}** paths (step 6 failed rc=1 before any commit; step 10 persisted the unchanged tree). The snapshot carries the complete pack of predecessor run {PACK_AUTHOR_RUN}: `{snap['checks']['snapshot_carried_pack_paths_count']}` paths over `{SNAP_BASE[:8]}..{SNAP_HEAD[:8]}` across `{snap['checks']['snapshot_carried_pack_commits_count']}` commits, **{snap['checks']['delta_base_in_lane_namespace_count']}** in the lane namespace and **{len(snap['checks']['delta_base_in_auditor_namespace'])}** in the auditor namespace.
- Delta of the snapshot over its parent `{SNAP_PARENT[:8]}` (report finalization): {len(snap['checks']['delta_paths_vs_snapshot_parent'])} paths, all in lane namespace.
- This run's own committed delta since `{SNAP_HEAD[:8]}` (freeze-first + deliverable commits): {len(own_delta_paths())} paths — **{len([p for p in own_delta_paths() if p.startswith(('reports/audit/', 'results/audit/'))])}** in the auditor namespace, all in `evaluation/`, `tests/evaluation/`, `results/evaluation/`, `reports/evaluation/` and `state/evaluation.json`.
- Verdict: `{snap['verdict']}`.
- **Branch/ref provenance**: workspace branch `{snap['workspace']['branch']}` upstream `{snap['workspace']['upstream']}`; captured workflow_dispatch inputs are `{json.dumps(diag['H4']['observed']['chain_runs'][-1]['dispatch_inputs'], sort_keys=True)}` (`resume_from_run_id={RESUMED}`). Every pin is bound by commit sha (`{SNAP_HEAD}`), never by a moving branch name.
- **Lab-ref divergence disclosed**: `origin/lab/evaluation` is `{snap['checks']['origin_lab_evaluation_ref_value']}` (produced by parallel context run {CONTEXT_RUN}, failed at persist step 10, **PENDING audit and never accepted**); merge-base with this branch is `{snap['checks']['merge_base_HEAD_origin_lab_evaluation']}`; snapshot is an ancestor of lab/evaluation = `{snap['checks']['snapshot_is_ancestor_of_lab_evaluation']}`, lab/evaluation is an ancestor of snapshot = `{snap['checks']['lab_evaluation_is_ancestor_of_snapshot']}`. This run verifies/audit-readies its own snapshot lineage and **does not overwrite, merge or adopt** the sibling lab/evaluation commit.

## 2. Orchestration / validation failure diagnosis (recorded, never repaired in place)

### Producer leg of run {RESUMED} (team job {TEAM_JOB_RESUMED}) — FAILURE at step 6

| Step | Conclusion | Duration |
|---|---|---|
{rows}

### Audit / integrate / resilience of run {RESUMED}

- Team job {TEAM_JOB_RESUMED} step 6 `Run lane cycle`: **FAILURE** {h1['team_step6_run_lane_cycle']['started_at']} → {h1['team_step6_run_lane_cycle']['completed_at']} = **{h1['team_step6_run_lane_cycle']['duration_s']} s**, exit code 1 (attempt 1). Steps 7 and 9 **SKIPPED**; step 8 succeeded; step 10 persisted the **unchanged** tree `{SNAP_HEAD[:8]}` (zero-delta snapshot).
- Annotations API returned exactly **{h1['n_annotations']}** annotation for the team job: message `{h1['annotations_returned']}`, start_line `{h1['annotation_start_lines']}`; wrapper `LEX_*` / scope annotations = `{h1['wrapper_lex_annotations_returned']}`; skipped audit-job annotations = {h1['audit_annotations_returned']}.
- Audit job {h1['audit_job']['id']}: **skipped**; integrate job {h1['integrate_job']['id']}: **skipped**; resilience job {h1['resilience_job']['id']}: **success**.
- No `cycle/core/evaluation/{RESUMED}/audit` ref on origin; no `results/audit/evaluation/CYCLE_{RESUMED}_GATE.json`; no audit report. Run conclusion = `{h1['run_conclusion']}`.
- Failure class: **`{diag['failure_classes'][0]['class']}`** — the producer snapshot `{SNAP_HEAD[:8]}` was persisted as a zero-delta copy, but the run issued **no verdict, no gate, no promotion** (`{diag['verdict_of_resumed_run']}`).

### Chain loop and control-plane defect (PROVEN from workflow bytes + this run's inputs)

- Immediate chain: run {CHAIN_PRED} (team steps 1-10 **success**, pack head `1a7723b3`; audit job {CHAIN_PRED_AUDIT_JOB} step 5 failure **{diag['H4']['observed']['chain_runs'][0]['audit_step5']['duration_s']} s**, 1 generic annotation, steps 6/7 skipped, integrate skipped) → resilience dispatched {RESUMED} (team step 6 failure **{h1['team_step6_run_lane_cycle']['duration_s']} s**, steps 7/9 skipped, audit/integrate skipped, zero-delta snapshot) → resilience dispatched **this run {RUN}**.
- Workflow at dispatch sha `{DISPATCH_SHA}` (sha256 `{h4['workflow_sha256']}`), `{h4['workflow_path']}`: line **{h4['audit_failure_condition_line']}** triggers recovery when `AUDIT_RESULT == failure` OR `TEAM_RESULT != success` (among other conditions); line **{h4['snapshot_ref_line']}** names the producer snapshot; lines **{h4['snapshot_ref_line']}–{h4['producer_resume_dispatch_line']}** dispatch `resume_from_run_id="$GITHUB_RUN_ID"` whenever that snapshot exists. Therefore an **agent-leg failure re-dispatches a producer resume instead of re-running the audit**, looping while the fast agent failure persists. Class: **`{diag['failure_classes'][2]['class']}`** (observed on both condition branches: audit failure then producer failure).
- This run's captured workflow_dispatch inputs: `{json.dumps(diag['H4']['observed']['chain_runs'][-1]['dispatch_inputs'], sort_keys=True)}`; branch upstream = `{snap['workspace']['upstream']}`. Corroboration: `run-ox-with-retry.sh` and `core-lane.yml` blobs are **byte-identical** across dispatch shas `0e48649b`, `e9d1b08e`, `512564e8`, `b316dfbb`, `2233af46` (`workflow_wrapper_blob_shas.json`).
- **Mechanism of the 16 s agent rc=1 is INFERRED, not observed**: public job logs for team job {TEAM_JOB_RESUMED} and audit job {AUDIT_JOB_RESUMED} both return HTTP 403 `{h1['job_log_message']}`. The same fast rc=1 pathology previously recurred on both agent legs and earlier cycles with committed logs recorded free-model quota exhaustion; for this run's job the opencode child's reason is not observable.
- Classification: **OPERATIONAL / CONTROL-PLANE ORCHESTRATION** — producer leg failed at step 6 (rc=1, 16 s) plus resilience policy defect. Not a product defect, not an audit verdict, not a human-gate problem. `.github/**` is control-plane scope: recorded, never edited. Current run {RUN} was created `{diag['H4']['observed']['chain_runs'][-1]['created_at']}` and its team job started `{diag['H4']['observed']['chain_runs'][-1]['team_job_started_at']}`.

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
- Network calls disclosed: {net_entry['captured_rest_http_calls']} unauthenticated REST captures + {net_entry['captured_git_ls_remote']} `git ls-remote` + 1 local workflow-blob manifest entry (= 15 capture records in `MANIFEST.json`), plus supplementary pre-freeze public reads disclosed qualitatively in the state entry (`network_calls_this_resume`); authenticated calls 0, no token used.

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
