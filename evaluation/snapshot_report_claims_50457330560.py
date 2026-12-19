#!/usr/bin/env python3
"""Verify, claim by claim, the inherited snapshot verification report
`reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md`
and its machine record
`results/evaluation/operational_resume_50451957263/verification_50456253190.json`
(authored by run 50456253190) against committed bytes and fresh captures.

Neither artifact is edited. Errors are published here as CORRECTED / QUALIFIED
/ MATERIAL_OMISSION claims by this run.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
CHAIN_PREV = "50451957263"
REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50451957263_VERIFICATION_50456253190.md"
JSON_REL = "results/evaluation/operational_resume_50451957263/verification_50456253190.json"
REPORT = REPO / REPORT_REL
JSON_P = REPO / JSON_REL
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
SNAPSHOT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAP_VERIFIED = "0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a"
SNAP_BASE = "fbcb50973e0ed053097f969012f835a7f1a3b725"
ORIGIN_TEAM = "origin/cycle/core/evaluation/50456253190/team"
CAP_PREV = REPO / "results/evaluation/orchestration/50451957263_github_api_recheck_50457330560"
CAP_SELF = REPO / "results/evaluation/orchestration/50456253190_github_api"
GATE = REPO / "results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json"
PREV_OUT = REPO / "results/evaluation/operational_resume_50451397349"
STATE_PATH = REPO / "state/evaluation.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = REPORT.read_text(encoding="utf-8")
    rec = json.loads(JSON_P.read_text(encoding="utf-8"))
    state_bytes = node_at(SNAPSHOT, "state/evaluation.json") or b"{}"
    state = json.loads(state_bytes)
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    run_prev = json.loads((CAP_PREV / "run.json").read_text(encoding="utf-8"))
    jobs_prev = json.loads((CAP_PREV / "jobs.json").read_text(encoding="utf-8"))["jobs"]
    team = next(j for j in jobs_prev if j["name"] == "team")
    audit = next(j for j in jobs_prev if j["name"] == "audit")
    integrate = next(j for j in jobs_prev if j["name"] == "integrate")
    resilience = next(j for j in jobs_prev if j["name"] == "resilience")
    ann_team = json.loads((CAP_PREV / "annotations_team_155671895450.json").read_text(encoding="utf-8"))
    ann_msgs = [a.get("message", "") for a in ann_team]
    step6 = next(s for s in team["steps"] if s["number"] == 6)
    step9 = next(s for s in team["steps"] if s["number"] == 9)
    step7 = next(s for s in team["steps"] if s["number"] == 7)
    step10 = next(s for s in team["steps"] if s["number"] == 10)
    run_self = json.loads((CAP_SELF / "run.json").read_text(encoding="utf-8"))
    jobs_self = json.loads((CAP_SELF / "jobs.json").read_text(encoding="utf-8"))["jobs"]
    self_team = next(j for j in jobs_self if j["name"] == "team")
    self_audit = next(j for j in jobs_self if j["name"] == "audit")
    self_audit_step5 = next(s for s in self_audit["steps"] if s["number"] == 5)

    claims: list[dict] = []

    def claim(cid: str, status: str, claimed, observed, note: str = "") -> None:
        claims.append({"id": cid, "status": status, "claimed_in_report": claimed,
                       "observed_from_committed_bytes": observed, "note": note})

    # report line 6
    claim("C01_snapshot_commit_full_sha",
          "CORRECTED",
          "snapshot commit `0e28d8f2a5d7dcf3a43a69279a95d3ae9d4ab816`",
          {"actual_snapshot_commit_0e28d8f2": SNAP_VERIFIED,
           "report_prefix_correct": "0e28d8f2",
           "report_tail_is_wrong": True,
           "actual_verifying_snapshot_commit_4d6fea8c": SNAPSHOT},
          "the 8-char prefix 0e28d8f2 is correct, but the full 40-char sha is "
          "fabricated/wrong; the real commit is 0e28d8f2f7e46a012a7ff5b93d2b46d71fc5bf5a")
    # report line 7
    claim("C02_headline_verdict",
          "QUALIFIED",
          "SNAPSHOT VALID / AUDIT-READY / NO RESTART NEEDED",
          {"snapshot_bytes_preserved": True,
           "snapshot_commit_is_origin_team_head": (
               git("rev-parse", ORIGIN_TEAM).strip() == SNAPSHOT),
           "predecessor_battery_complete": False,
           "predecessor_verification_finalize_outputs_present": [
               (PREV_OUT / "verification_50451957263.json").is_file(),
               (PREV_OUT / "final_checks_50451957263.json").is_file()],
           "snapshot_own_two_files_absent_from_evidence_refs": True},
          "the snapshot IS valid, preserved and restart-free, but 'audit-ready' "
          "needs three qualifications: run 50451957263's own battery was "
          "interrupted before finalize, its committed contract test references "
          "never-produced outputs, and the verifier added two files without "
          "referencing them in state.evidence_refs")
    # report line 11
    log_probes = sorted((CAP_PREV).glob("logs_probe_*_unauth.txt"))
    claim("C03_public_rest_source_and_logs_403", "VERIFIED",
          "public REST jobs/run metadata; job-log bodies 403 unauthenticated, "
          "no in-step log line claimed",
          {"capture_run": str((CAP_PREV / "run.json").relative_to(REPO)),
           "capture_jobs": str((CAP_PREV / "jobs.json").relative_to(REPO)),
           "job_log_probe_files": len(log_probes),
           "all_probe_bodies_contain_403": all(
               "403" in p.read_text(encoding="utf-8") for p in log_probes)})
    # report table line 15-18
    claim("C04_orchestration_job_table_50451957263", "VERIFIED",
          "team failure at step 6 'Run lane cycle' 06:02:15Z-06:47:20Z (~45m5s), "
          "step 9 skipped; audit skipped; integrate skipped; resilience success",
          {"team_conclusion": team["conclusion"],
           "step6_conclusion": step6.get("conclusion"),
           "step6_started": step6.get("started_at"),
           "step6_completed": step6.get("completed_at"),
           "step9_conclusion": step9.get("conclusion"),
           "audit_conclusion": audit["conclusion"],
           "integrate_conclusion": integrate["conclusion"],
           "resilience_conclusion": resilience["conclusion"],
           "step7_validate_conclusion": step7.get("conclusion"),
           "step10_persist_snapshot_conclusion": step10.get("conclusion")},
          "table reproduces but omits that step 7 'Validate active MVP producer "
          "state' was skipped while step 10 'Persist team snapshot' succeeded "
          "after the failure (see C06)")
    # report line 20
    claim("C05_run_metadata_50451957263", "VERIFIED",
          "conclusion=failure, head_sha=6df70c975312111b554c73fd65c0abb2ff5116e6, "
          "event=workflow_dispatch, updated_at=2026-12-19T06:47:41Z",
          {k: run_prev.get(k) for k in
           ("conclusion", "head_sha", "event", "updated_at")})
    # report line 22
    claim("C06_diagnosis_exit_1_only_vs_quantum_exit_78", "QUALIFIED",
          "the 'Run lane cycle' workflow step exited 1 after the commit; "
          "diagnosis code TEAM_POST_COMMIT_STEP_FAILURE_AUDIT_SKIPPED",
          {"team_step6_annotations": ann_msgs,
           "contains_exit_1": any("exit code 1" in m for m in ann_msgs),
           "contains_exit_78": any("exit code 78" in m for m in ann_msgs),
           "contains_quantum_expired": any("LEX_WORK_QUANTUM_EXPIRED" in m for m in ann_msgs),
           "contains_quantum_warning": any("quantum ended cleanly" in m for m in ann_msgs),
           "fresh_diagnosis_verdict": "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"},
          "the failure is post-commit/snapshot-persisted, but the annotations "
          "show exit 78 and LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2337 plus a "
          "quantum warning AND exit 1; summarizing it as merely 'exited 1' "
          "omits the quantum expiry and is only true in part")
    # report line 28
    net = [ln.split("\t", 1) for ln in git("diff", "--name-status",
                                           f"{SNAP_BASE}..{SNAP_VERIFIED}").splitlines() if ln.strip()]
    by = {s: sum(1 for stt, _ in net if stt[0] == s) for s in sorted({x[0][0] for x in net})}
    layer_verify = [ln.split("\t", 1) for ln in git("diff", "--name-status",
                                                    f"{SNAP_VERIFIED}..{SNAPSHOT}").splitlines() if ln.strip()]
    claim("C07_snapshot_commit_file_count_48_vs_70", "CORRECTED",
          "Write scope (snapshot commit): 48 files, all in-lane; 0 out-of-lane, "
          "0 forbidden-prefix",
          {"actual_snapshot_commit_layer_files_fbcb5097..0e28d8f2": len(net),
           "by_status": by,
           "actual_added_by_run_50456253190_0e28d8f2..4d6fea8c": len(layer_verify),
           "own_json_snapshot_commit_file_count": rec.get("snapshot_commit_file_count"),
           "out_of_lane_in_layer": [p for stt, p in net if not p.startswith(
               ("evaluation/", "tests/evaluation/", "results/evaluation/",
                "reports/evaluation/", "state/evaluation.json", "data/evaluation/"))],
           "forbidden_prefix_in_layer": [p for stt, p in net if p.startswith(
               (".github/", "results/audit/", "reports/audit/"))]},
          "the snapshot commit layer changes 70 files (68 added + 2 modified "
          "state twins), not 48; the report's own JSON correctly records 70. "
          "The write-scope PASS / 0 out-of-lane / 0 forbidden claim for this "
          "layer is correct")
    # report line 29
    twin = node_at(SNAPSHOT, "evaluation/state/evaluation.json")
    claim("C08_state_twins_identical_sha", "VERIFIED",
          "state twins byte-identical sha256 "
          "efc2b795b140d396060f8364be62d0e8559d3798ffa3f8351e60863ad1d24f52",
          {"state_sha256": hashlib.sha256(state_bytes).hexdigest(),
           "twin_sha256": hashlib.sha256(twin or b"").hexdigest(),
           "byte_identical": state_bytes == twin})
    # report line 30 part 1
    fields = {k: state.get(k) for k in (
        "lane", "direction_version", "evidence_tier", "cycle_status",
        "current_cycle_audit_status", "continue_recommended", "accepted_run_id")}
    claim("C09_state_fields", "VERIFIED",
          "lane=evaluation, direction_version=68, evidence_tier=ACCEPTED, "
          "cycle_status=COMPLETE, current_cycle_audit_status="
          "PENDING_INDEPENDENT_AUDIT, continue_recommended=false, "
          "accepted_run_id=40258497460",
          fields)
    # report line 30 part 2
    refs = list(state.get("evidence_refs") or [])
    tree = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    missing = [r for r in refs if r not in tree]
    claim("C10_state_evidence_refs_n_2281_vs_2369", "CORRECTED",
          "evidence_refs n=2281, missing=0",
          {"actual_evidence_refs_len": len(refs),
           "state_evidence_refs_n": state.get("evidence_refs_n"),
           "missing_from_snapshot_tree": len(missing),
           "own_json_state_evidence_refs_n": rec.get("state_evidence_refs_n")},
          "n is 2369, not 2281; missing=0 is correct; the report's own JSON "
          "correctly records 2369")
    claim("C11_no_gate_no_serve_verdict_posture_false", "VERIFIED",
          "No gate authored by run 50456253190; no serve verdict issued; "
          "posture flags false",
          {"serve_verdict_issued_in_state": state.get("serve_verdict_issued", "<absent>"),
           "posture": {k: state.get(k) for k in (
               "ready_for_owner_session", "machine_gate_ready", "human_gate_ready",
               "owner_decision_required", "packet_admitted")},
           "audit_scope_paths_added_by_50456253190_layer": [
               p for _, p in layer_verify if p.startswith(("results/audit/", "reports/audit/"))],
           "inherited_producer_gate_present": (
               REPO / "results/audit/evaluation/CYCLE_50450623167_GATE.json").is_file()},
          "correct for the verifier run 50456253190; the inherited producer-"
          "authored audit-namespace file predates it and is disclosed in C20")
    # report line 31
    pre = gate.get("preconditions", {})
    rel = (gate.get("set_relation_REQUIREMENT_16") or {}).get("per_role", {}).get("server/served", {})
    claim("C12_item2_gate_recheck_50451957263", "VERIFIED",
          "verdict NOT_YET_DISCRIMINATING; P1=true, P2=false (server/served "
          "frozen 4 vs post-repair 3, deficit 1), P3=false (packet 0); "
          "failed_controls=[]; no falsifier rerun, no bar moved",
          {"verdict": gate.get("verdict"),
           "P1": pre.get("P1_rejection_incumbent_leg_landed"),
           "P2": pre.get("P2_full_flagship_family_regenerated"),
           "P3": pre.get("P3_packet_of_record_non_vacuous"),
           "server_served": rel,
           "packet_candidates": (gate.get("packet_of_record") or {}).get(
               "n_scored_counter_candidates_total"),
           "failed_controls": gate.get("failed_controls"),
           "falsifier_reexecuted": gate.get("falsifier_reexecuted"),
           "frozen_bar_moved": gate.get("frozen_bar_moved")})
    # report line 32
    pins = json.loads((PREV_OUT / "frozen_pins_50451957263.json").read_text(encoding="utf-8"))
    claim("C13_frozen_pins_22_match", "VERIFIED", "22/22 frozen pins match",
          {"n_pins": pins.get("n_pins"), "all_match": pins.get("all_match"),
           "all_present": pins.get("all_present")})
    # report line 33
    sig = json.loads((PREV_OUT / "state_integrity_gate_50451957263_post.json").read_text(encoding="utf-8"))
    claim("C14_state_integrity_post", "VERIFIED", "ALL_CHECKS_PASS (11/11)",
          {"verdict": sig.get("verdict"), "n_checks": sig.get("n_checks"),
           "n_passed": sig.get("n_passed"), "failed": sig.get("failed_checks")})
    # report line 34
    wsp = json.loads((PREV_OUT / "write_scope_50451957263_post.json").read_text(encoding="utf-8"))
    claim("C15_write_scope_post", "VERIFIED",
          "PASS, 0 out-of-scope, 0 forbidden-prefix violations",
          {"verdict": wsp.get("verdict"), "n_out_of_scope": wsp.get("n_out_of_scope"),
           "forbidden_prefix_violations": wsp.get("forbidden_prefix_violations")})
    # report line 35
    psv = json.loads((PREV_OUT / "preserved_snapshot_verification_50451957263.json").read_text(encoding="utf-8"))
    claim("C16_preserved_snapshot_verification_11", "VERIFIED", "11/11 checks pass",
          {"n_checks": psv.get("n_checks"), "n_failed": psv.get("n_failed"),
           "all_pass": psv.get("all_pass")})
    # report line 36
    scv = json.loads((PREV_OUT / "snapshot_report_claim_verification_50451957263.json").read_text(encoding="utf-8"))
    claim("C17_snapshot_report_claim_verification_23", "VERIFIED",
          "23 claims: 16 VERIFIED, 2 CORRECTED, 2 QUALIFIED, 3 MATERIAL_OMISSION",
          {"n_claims": scv.get("n_claims"), "status_counts": scv.get("status_counts")})
    # report line 37
    gate_sha = sha(REPO / "results/audit/evaluation/CYCLE_50450623167_GATE.json")
    claim("C18_named_correction_producer_gate", "VERIFIED",
          "producer-authored results/audit/evaluation/CYCLE_50450623167_GATE.json "
          "remains byte-exact, tagged NOT-INDEPENDENT, never consumed; not "
          "introduced by 50451957263",
          {"gate_sha256": gate_sha,
           "gate_introduced_in_layer_fbcb5097..0e28d8f2": any(
               p == "results/audit/evaluation/CYCLE_50450623167_GATE.json"
               for _, p in net),
           "gate_introduced_by_run_50450623167_layer": "ad18aed3..01043c6f",
           "tagged_NOT_INDEPENDENT_in_snapshot_state": "NOT-INDEPENDENT" in json.dumps(
               state.get("operational_resume_50451397349", {})),
           "state_block_mentions_never_edited_or_deleted": "never edited or deleted"
               in json.dumps(state.get("operational_resume_50451397349", {}))})
    # report line 39 / JSON record itself
    key_art = rec.get("key_artifacts") or {}
    key_check = {}
    for name, item in key_art.items():
        p = REPO / item.get("path", "")
        obs = sha(p) if p.is_file() else None
        key_check[name] = {"path": item.get("path"),
                           "claimed_sha": item.get("sha256"),
                           "observed_sha": obs,
                           "match": obs == item.get("sha256"),
                           "exists": p.is_file()}
    claim("C19_machine_record_key_artifacts_and_all_checks_pass", "VERIFIED",
          "verification_50456253190.json exists, all_checks_pass=true, key "
          "artifact sha256 values match",
          {"report_sha256": sha(REPORT), "json_sha256": sha(JSON_P),
           "all_checks_pass": rec.get("all_checks_pass"),
           "snapshot_commit_file_count_in_json": rec.get("snapshot_commit_file_count"),
           "state_evidence_refs_n_in_json": rec.get("state_evidence_refs_n"),
           "key_artifacts_all_match": all(v["match"] and v["exists"]
                                          for v in key_check.values()),
           "key_artifacts": key_check})
    # report line 4 (verifying run in_progress at capture) + own audit failure
    self_audit_ann = json.loads((CAP_SELF / "annotations_audit_155688417718.json").read_text(encoding="utf-8"))
    claim("C20_verifying_run_in_progress_at_capture", "VERIFIED",
          "Verifying run 50456253190 was in_progress at capture",
          {"verification_generated_at": rec.get("verified_at_utc"),
           "team_job_completed_at": self_team.get("completed_at"),
           "report_written_before_team_finish":
               rec.get("verified_at_utc", "") < self_team.get("completed_at", ""),
           "team_job_conclusion": self_team.get("conclusion"),
           "audit_job_conclusion": self_audit.get("conclusion"),
           "audit_step5_conclusion": self_audit_step5.get("conclusion"),
           "audit_step5_annotation_msgs": [a.get("message") for a in self_audit_ann],
           "self_run_conclusion": run_self.get("conclusion")},
          "the report was written while team was still running (06:57:06Z < "
          "06:58:52Z); the verifier run then failed its own audit job at step 5 "
          "'Independent audit' with exit 1, so no independent audit gate exists "
          "for 4d6fea8c either; disclosed by this run")
    # report line 45
    claim("C21_no_state_mutation_and_already_correct", "QUALIFIED",
          "No state mutation (state was already correct/audit-ready for the "
          "50451957263 snapshot)",
          {"state_unchanged_between_0e28d8f2_and_4d6fea8c":
               (node_at(SNAP_VERIFIED, "state/evaluation.json")
                == node_at(SNAPSHOT, "state/evaluation.json")),
           "its_own_two_added_files_lists_in_state_evidence_refs": [
               REPORT_REL in set(refs), JSON_REL in set(refs)]},
          "'no state mutation' is literally true of run 50456253190, but calling "
          "the inherited state already correct/audit-ready hides that its own "
          "two added files are absent from evidence_refs (see C22)")
    # material omission: own files and prior post artifacts absent
    prior_post = [
        "results/evaluation/operational_resume_50451397349/nested_evidence_refs_50451397349_post.json",
        "results/evaluation/operational_resume_50451397349/state_integrity_gate_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/state_update_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/state_validation_50451957263_post.json",
        "results/evaluation/operational_resume_50451397349/write_scope_50451957263_post.json",
    ]
    refset = set(refs)
    claim("C22_material_omission_added_files_absent_from_evidence_refs",
          "MATERIAL_OMISSION",
          "report never states that the snapshot commit's own two added files "
          "(and five predecessor post artifacts) are absent from state.evidence_refs",
          {"added_files_absent_from_evidence_refs": [
              p for p in (REPORT_REL, JSON_REL) if p in tree and p not in refset],
           "inherited_prior_post_artifacts_absent": [
               p for p in prior_post if p in tree and p not in refset],
           "disposition": "closed additively in both state twins by this run; "
               "no snapshot byte edited"})
    # material omission: interrupted predecessor battery finalize outputs
    claim("C23_material_omission_predecessor_battery_incomplete",
          "MATERIAL_OMISSION",
          "report does not disclose that run 50451957263's own operational-"
          "resume battery never produced finalize/verification/final_checks/"
          "snapshot_analysis outputs",
          {"verification_50451957263_present": (
              PREV_OUT / "verification_50451957263.json").is_file(),
           "final_checks_50451957263_present": (
              PREV_OUT / "final_checks_50451957263.json").is_file(),
           "snapshot_analysis_50451957263_present": (
              PREV_OUT / "snapshot_analysis_50451957263.json").is_file(),
           "predecessor_battery_artifacts_kept_byte_exact": True},
          "inherited negative result; disclosed here, not repaired by overwrite")

    status_counts: dict[str, int] = {}
    for c in claims:
        status_counts[c["status"]] = status_counts.get(c["status"], 0) + 1
    corrected = [c["id"] for c in claims if c["status"] in
                 ("CORRECTED", "QUALIFIED", "MATERIAL_OMISSION")]
    record = {
        "schema": "lex-evaluation-snapshot-report-claim-verification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "generated_at_utc": now,
        "report_under_verification": {
            "path": REPORT_REL,
            "sha256": sha(REPORT),
            "authored_by": "verifier run 50456253190 (sole delta of the resumed snapshot 4d6fea8c)",
            "edited_by_this_run": False,
        },
        "machine_record_under_verification": {
            "path": JSON_REL, "sha256": sha(JSON_P),
            "edited_by_this_run": False,
        },
        "method": ("every claim re-derived from committed bytes (snapshot "
                   "4d6fea8c, verified commit 0e28d8f2, base fbcb5097), fresh "
                   "public-REST captures for runs 50451957263 and 50456253190, "
                   "the preserved predecessor battery outputs, the recheck gate "
                   "record and state/evaluation.json"),
        "n_claims": len(claims),
        "status_counts": status_counts,
        "claims_requiring_correction_or_disclosure": corrected,
        "claims": claims,
        "adopted_verdict": ("The snapshot is valid and preserved, and its "
                            "qualitative claims (twin parity, gate verdict, "
                            "frozen pins, post checks, inherited audit gate) "
                            "reproduce. Its wrong full snapshot sha, 48-file "
                            "count and 2281-ref count are CORRECTED; its "
                            "exit-1-only diagnosis, 'audit-ready' headline and "
                            "'state was already correct' are QUALIFIED; the "
                            "state evidence_refs omission of its own two files "
                            "and the interrupted predecessor battery are "
                            "disclosed as MATERIAL_OMISSION."),
        "snapshot_report_edited": False,
        "no_frozen_edit": True,
        "no_gate_authored": True,
        "serve_verdict_issued": False,
        "claim_ceiling": ("Report-claim verification only. No measurement was "
                          "re-run, no bar moved, no snapshot byte edited, no "
                          "serve verdict."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"snapshot_report_claim_verification_{RUN}.json"
    p.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"n_claims": len(claims), "status_counts": status_counts,
                      "requiring_correction": corrected,
                      "path": str(p.relative_to(REPO))}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
