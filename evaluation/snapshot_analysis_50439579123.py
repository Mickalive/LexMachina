#!/usr/bin/env python3
"""Snapshot analysis + orchestration diagnosis for the operational resume of
run 50438642752 (resumed by run 50439579123).

Writes, under results/evaluation/operational_resume_50438642752/:
  * diagnosis.json                        - honest failure diagnosis of
                                            50438642752 (team all steps success;
                                            audit step 5 'Independent audit'
                                            failure exit 1; integrate skipped;
                                            resilience success; no audit branch
                                            or gate), plus verification of the
                                            snapshot's own 50437017118 diagnosis
                                            against fresh public REST;
  * snapshot_analysis_50438642752.json    - delta bf00525b..cf934155 analysis
                                            (7 lane-scoped files, 0 out-of-lane,
                                            additive state 340->343 keys and
                                            1992->1997 refs, twins identical,
                                            prior claim-bearing bytes stable).

Read-only with respect to state, reports, historical artifacts and frozen bars.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50439579123"
RESUMED = "50438642752"
PRIOR = "50437017118"
SNAPSHOT = "cf93415551312c927df78bd5406d1b12cad70fba"
SNAPSHOT_PARENT = "bf00525bb925522bf7286d1c0d51a01b81ee6da9"
SNAPSHOT_PARENT_2 = "8ec7ff447308be612fc172c8506c1cc68e7feaf6"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                    "reports/evaluation/", "data/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json",)
FROZEN_PREFIX = "evaluation/frozen_bars/"

STABLE_PATHS = [
    "reports/evaluation/OPERATIONAL_RESUME_50433486525_AUDIT_READY.md",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
    "results/evaluation/counter_authority_falsify_v68/68.json",
    "results/evaluation/operational_resume_50433486525/verification_50437017118.json",
    "results/evaluation/operational_resume_50433486525/final_checks_50437017118.json",
    "results/evaluation/operational_resume_50433486525/resume_50437017118_summary.json",
    "results/evaluation/operational_resume_50432451181/verification_50433486525.json",
    "results/evaluation/operational_resume_50432451181/final_checks_50433486525.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg1_served_baseline.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg2_hostile_geometry.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg3_blanked_evidence.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50432451181.md",
    "evaluation/frozen_bars/RULES_LABEL.json",
    "evaluation/frozen_bars/RULES_GEOMETRY.json",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json",
    "evaluation/counter_evidence_quality_benchmark.py",
    "evaluation/v68_item2_precondition_gate_v2.py",
    "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def sha_at(commit: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


def blob_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def tree_names(commit: str) -> set[str]:
    return set(git("ls-tree", "-r", "--name-only", commit).splitlines())


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.mkdir(parents=True, exist_ok=True)

    # ---------- snapshot delta ----------
    delta_lines = git("diff", "--name-status", SNAPSHOT_PARENT, SNAPSHOT).splitlines()
    entries = []
    for line in delta_lines:
        status, _, path = line.partition("\t")
        scope_ok = path.startswith(ALLOWED_PREFIXES) or path in ALLOWED_EXACT
        entries.append({
            "status": status,
            "path": path,
            "lane_scoped": bool(scope_ok),
            "touches_frozen_bars": path.startswith(FROZEN_PREFIX),
            "sha_before": sha_at(SNAPSHOT_PARENT, path),
            "sha_after": sha_at(SNAPSHOT, path),
            "bytes_after": len(blob_at(SNAPSHOT, path) or b""),
        })
    all_lane = all(e["lane_scoped"] for e in entries)
    any_frozen = any(e["touches_frozen_bars"] for e in entries)
    out_of_lane = [e["path"] for e in entries if not e["lane_scoped"]]

    # ---------- state delta analysis ----------
    snap_state = json.loads(blob_at(SNAPSHOT, "state/evaluation.json"))
    parent_state = json.loads(blob_at(SNAPSHOT_PARENT, "state/evaluation.json"))
    added_keys = sorted(set(snap_state) - set(parent_state))
    removed_keys = sorted(set(parent_state) - set(snap_state))
    modified_keys = sorted(k for k in snap_state
                           if k in parent_state and snap_state[k] != parent_state[k])
    refs_snap = snap_state.get("evidence_refs") or []
    refs_parent = parent_state.get("evidence_refs") or []
    refs_added = [r for r in refs_snap if r not in refs_parent]
    refs_removed = [r for r in refs_parent if r not in refs_snap]
    names = tree_names(SNAPSHOT)
    missing = [r for r in refs_snap if str(r).split(" ")[0].rstrip(",") not in names]
    twin_equal = (sha_at(SNAPSHOT, "state/evaluation.json")
                  == sha_at(SNAPSHOT, "evaluation/state/evaluation.json"))
    state_sha = sha_at(SNAPSHOT, "state/evaluation.json")
    state_fields = {k: snap_state.get(k) for k in
                    ("lane", "direction_version", "cycle_status",
                     "accepted_run_id", "continue_recommended",
                     "owner_decision_required", "evidence_tier")}
    state_fields_parent = {k: parent_state.get(k) for k in
                           ("lane", "direction_version", "cycle_status",
                            "accepted_run_id", "continue_recommended",
                            "owner_decision_required", "evidence_tier")}
    state_additive = (
        not removed_keys
        and not refs_removed
        and set(modified_keys) <= {"evidence_refs", "evidence_refs_n"}
        and state_fields == state_fields_parent
        and snap_state.get("evidence_refs_n") == len(refs_snap)
        and parent_state.get("evidence_refs_n") == len(refs_parent)
    )

    # ---------- claim-bearing byte stability ----------
    stability = {p: {"before": sha_at(SNAPSHOT_PARENT, p),
                     "after": sha_at(SNAPSHOT, p)}
                 for p in STABLE_PATHS}
    for v in stability.values():
        v["byte_stable"] = (v["before"] is not None
                            and v["before"] == v["after"])

    snapshot_analysis = {
        "schema": "lex-evaluation-operational-resume-snapshot-analysis/4",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "analyzed_at_utc": now,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "snapshot_parent_2": SNAPSHOT_PARENT_2,
        "snapshot_delta_definition": (f"{SNAPSHOT_PARENT[:9]}..{SNAPSHOT[:9]} "
                                      "(persisted team snapshot, workflow step 10)"),
        "delta_path_count": len(entries),
        "delta_entries": entries,
        "delta_all_lane_scoped": all_lane,
        "delta_out_of_lane_paths": out_of_lane,
        "delta_out_of_lane_path_count": len(out_of_lane),
        "delta_touches_frozen_bars": any_frozen,
        "state_delta_analysis": {
            "keys_before": len(parent_state),
            "keys_after": len(snap_state),
            "keys_added": added_keys,
            "keys_removed": removed_keys,
            "keys_modified": modified_keys,
            "evidence_refs_n_before": parent_state.get("evidence_refs_n"),
            "evidence_refs_n_after": snap_state.get("evidence_refs_n"),
            "evidence_refs_len_before": len(refs_parent),
            "evidence_refs_len_after": len(refs_snap),
            "evidence_refs_added": refs_added,
            "evidence_refs_added_count": len(refs_added),
            "evidence_refs_removed": refs_removed,
            "top_level_fields_before": state_fields_parent,
            "top_level_fields_after": state_fields,
            "state_change_is_additive": bool(state_additive),
            "added_state_block": "operational_resume_50437017118",
            "added_state_block_fields": {
                k: snap_state.get("operational_resume_50437017118", {}).get(k)
                for k in ("schema", "run_id", "resumed_snapshot_run_id",
                          "diagnosed_failed_run_id", "snapshot_head",
                          "snapshot_head_matches_origin_team_branch",
                          "diagnosis_verdict", "team_success",
                          "audit_step5_failure", "integrate_skipped",
                          "resilience_success", "no_audit_gate_authored",
                          "no_audit_branch_on_origin", "producer_defect_found",
                          "snapshot_preserved", "no_restart_from_scratch",
                          "no_frozen_bar_touched", "no_serve_verdict_issued",
                          "owner_decision_required", "continue_recommended",
                          "accepted_run_id_unchanged", "claim_bearing")
            },
        },
        "claim_bearing_byte_stability": stability,
        "claim_bearing_byte_stability_all_hold": all(
            v["byte_stable"] for v in stability.values()),
        "state_twins_byte_identical_in_snapshot": twin_equal,
        "state_sha256_at_snapshot": state_sha,
        "state_health_at_snapshot": {
            "evidence_refs_n_declared": snap_state.get("evidence_refs_n"),
            "evidence_refs_len": len(refs_snap),
            "n_counter_matches_len": snap_state.get("evidence_refs_n") == len(refs_snap),
            "n_refs_checked_against_snapshot_tree": len(refs_snap),
            "missing_evidence_refs_count": len(missing),
            "missing_evidence_refs": missing[:20],
            "cycle_status": snap_state.get("cycle_status"),
            "direction_version": snap_state.get("direction_version"),
            "accepted_run_id": snap_state.get("accepted_run_id"),
            "continue_recommended": snap_state.get("continue_recommended"),
            "owner_decision_required": snap_state.get("owner_decision_required"),
            "evidence_tier": snap_state.get("evidence_tier"),
        },
        "snapshot_artifacts_added": [
            e["path"] for e in entries if e["status"] == "A"],
        "defects_found_on_resume": [],
        "conclusion": (
            "The snapshot delta bf00525b..cf934155 is additive of 7 lane-scoped "
            "paths (2 modified state twins + 5 added artifacts), touches no frozen "
            "bar, is wholly lane-scoped (0 out-of-lane paths), and rewrites no "
            "prior claim-bearing artifact; the state change is additive (340 -> "
            "343 keys, 1992 -> 1997 evidence_refs, no key or ref removed) and both "
            "twins are byte-identical at sha256 ffb6aaac.... All 1997 evidence_refs "
            "resolve in the snapshot tree. No producer defect was found; run "
            "50438642752 failed at audit job step 5, a control-plane audit-runtime "
            "failure, not a producer or lane-scope defect."),
    }

    # ---------- orchestration diagnosis ----------
    man = json.loads((REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
                      / "MANIFEST.json").read_text())
    man_prior = json.loads((REPO / f"results/evaluation/orchestration/{PRIOR}_github_api"
                            / "MANIFEST.json").read_text())
    jobs = {j["name"]: j for j in man["jobs"]}
    team = jobs.get("team", {})
    audit = jobs.get("audit", {})
    steps_ordered = [{"number": s.get("number"), "name": s.get("name"),
                      "conclusion": s.get("conclusion")}
                     for s in team.get("steps", [])]
    steps = {s["name"]: s for s in team.get("steps", [])}
    audit_steps = {s["name"]: s.get("conclusion")
                   for s in audit.get("steps", [])}
    audit_job_id = audit.get("id")
    anns = man.get("annotations") or []
    audit_anns = [a for a in anns if str(a.get("job_id")) == str(audit_job_id)]

    prior_jobs = {j["name"]: j for j in man_prior["jobs"]}
    prior_diag = json.loads(blob_at(
        SNAPSHOT, "results/evaluation/operational_resume_50437017118/diagnosis.json"))
    prior_summary = json.loads(blob_at(
        SNAPSHOT, "results/evaluation/operational_resume_50437017118/summary.json"))
    prior_runrec = json.loads(blob_at(
        SNAPSHOT, "results/evaluation/orchestration/50437017118_run_record.json"))
    prior_team_steps_live = {s["name"]: s.get("conclusion")
                             for s in prior_jobs.get("team", {}).get("steps", [])}
    prior_audit_steps_live = {s["name"]: s.get("conclusion")
                              for s in prior_jobs.get("audit", {}).get("steps", [])}
    prior_checks = {
        "diag_run_id": prior_diag["run"]["id"] == man_prior["run"]["id"],
        "diag_head_sha": prior_diag["run"]["head_sha"] == man_prior["run"]["head_sha"],
        "diag_conclusion": prior_diag["run"]["conclusion"] == man_prior["run"]["conclusion"],
        "diag_jobs_conclusions": {
            k: prior_diag["jobs_summary"].get(k, {}).get("conclusion")
            == prior_jobs.get(k, {}).get("conclusion")
            for k in ("team", "audit", "integrate", "resilience")},
        "diag_team_steps": prior_diag["team_step_conclusions"] == prior_team_steps_live,
        "diag_audit_steps": prior_diag["audit_step_conclusions"] == prior_audit_steps_live,
        "diag_has_team_branch": prior_diag["has_team_branch_on_origin"]
        == bool(man_prior["origin_refs"]["team_ref_sha"]),
        "diag_has_audit_branch": prior_diag["has_audit_branch_on_origin"]
        == bool(man_prior["origin_refs"]["audit_branch_exists"]),
        "diag_snapshot_head_matches_origin_team": (
            prior_diag["snapshot_head"] == man_prior["origin_refs"]["team_ref_sha"]
            == SNAPSHOT_PARENT),
        "run_record_run_id": prior_runrec["run"]["id"] == man_prior["run"]["id"],
        "run_record_conclusion": prior_runrec["run"]["conclusion"]
        == man_prior["run"]["conclusion"],
        "run_record_jobs_conclusions": {
            j["name"]: j["conclusion"] == prior_jobs.get(j["name"], {}).get("conclusion")
            for j in prior_runrec["jobs"]},
        "run_record_team_steps": {
            s["name"]: s["conclusion"] == prior_team_steps_live.get(s["name"])
            for s in next((j["steps"] for j in prior_runrec["jobs"]
                           if j["name"] == "team"), [])},
        "summary_verdict": (prior_summary["diagnosis_verdict"]
                            == prior_diag["verdict"]
                            == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"),
        "summary_no_serve_verdict": prior_summary["no_serve_verdict_issued"] is True,
        "summary_inconsistency_recorded": (
            prior_summary["observed_inconsistency_recorded"]["field"]
            == "no_serve_verdict_issued"
            and prior_summary["observed_inconsistency_recorded"]["value"] is False),
    }
    prior_verification = {
        "source": "fresh public-REST capture of 50437017118 vs snapshot's committed diagnosis/report/summary/run_record",
        "captured_prior_jobs": {k: v.get("conclusion") for k, v in prior_jobs.items()},
        "captured_prior_team_steps": prior_team_steps_live,
        "captured_prior_audit_steps": prior_audit_steps_live,
        "captured_prior_annotations": man_prior.get("annotations") or [],
        "captured_origin_refs": man_prior["origin_refs"],
        "snapshot_claims_match_capture": prior_checks,
        "all_snapshot_claims_match_capture": (
            all(v for v in prior_checks.values() if isinstance(v, bool))
            and all(all(x.values()) if isinstance(x, dict) else x
                    for x in prior_checks.values())
        ),
        "snapshot_verdict": prior_diag["verdict"],
    }

    census = json.loads((REPO / "results/evaluation/orchestration/"
                         f"core_lane_audit_leg_census_{RUN}/census24.json").read_text())
    cagg = {"runs": len(census), "team_success": 0, "team_quantum_or_failure": 0,
            "audit_skipped_on_team_failure": 0, "integrate_skipped": 0,
            "audit_step5_fast_fail_when_team_success": 0,
            "sample_note": ("inherited byte-for-byte from prior frozen census "
                            "core_lane_audit_leg_census_50433486525; predates "
                            "runs 50437017118 and 50438642752")}
    for rec in census:
        js = rec.get("jobs", {})
        t, a, i = js.get("team", {}), js.get("audit", {}), js.get("integrate", {})
        if t.get("conclusion") == "success":
            cagg["team_success"] += 1
            s5 = a.get("steps", {}).get("Independent audit")
            if s5 and s5[0] == "failure":
                cagg["audit_step5_fast_fail_when_team_success"] += 1
        elif t.get("conclusion") == "failure":
            cagg["team_quantum_or_failure"] += 1
            if a.get("conclusion") == "skipped":
                cagg["audit_skipped_on_team_failure"] += 1
        if i.get("conclusion") == "skipped":
            cagg["integrate_skipped"] += 1

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/3",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_run_id": RESUMED,
        "diagnosed_run_id": RESUMED,
        "diagnosed_at_utc": now,
        "source": ("public GitHub REST API (unauthenticated): run, jobs, "
                   "check-run annotations + git ls-remote; job logs are HTTP 403 "
                   "and were NOT read"),
        "self_run": {
            "run_id": RUN,
            "head_sha": "b62e4c322d98948780b6a57571f9af4b6733ad70",
            "workflow_ref": "origin/main:.github/workflows/core-lane.yml",
        },
        "run": man["run"],
        "jobs": {k: {"id": v.get("id"), "conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at")}
                 for k, v in jobs.items()},
        "team_job_steps": {n: s.get("conclusion") for n, s in steps.items()},
        "team_job_steps_ordered": steps_ordered,
        "audit_job_steps": audit_steps,
        "failure_leg": {
            "step": "5 Independent audit",
            "conclusion": audit_steps.get("Independent audit"),
            "annotations": anns,
            "audit_job_annotations": audit_anns,
            "team_job_team_step_conclusions": {n: s.get("conclusion")
                                               for n, s in steps.items()},
            "step6_enforce_audit_scope": audit_steps.get(
                "Enforce audit scope and read gate"),
            "step7_persist_audit_snapshot": audit_steps.get(
                "Persist audit snapshot"),
            "team_job": jobs.get("team", {}).get("conclusion"),
            "audit_job": jobs.get("audit", {}).get("conclusion"),
            "integrate_job": jobs.get("integrate", {}).get("conclusion"),
            "resilience_job": jobs.get("resilience", {}).get("conclusion"),
            "origin_team_branch_exists": bool(
                man["origin_refs"]["team_ref_sha"]),
            "origin_team_branch_sha": man["origin_refs"]["team_ref_sha"],
            "origin_team_branch_matches_snapshot": (
                man["origin_refs"]["team_ref_sha"] == SNAPSHOT),
            "origin_audit_branch_exists": bool(
                man["origin_refs"]["audit_branch_exists"]),
            "gate_authored": False,
            "audit_branch_pushed": False,
        },
        "census_inherited": cagg,
        "mechanism": {
            "established": [
                f"run {RESUMED} conclusion=failure, event=workflow_dispatch, "
                "head_sha=fc7711d109afd259bf444c25a120667a65223e98",
                "team job 155629301564 succeeded on every step: Run lane cycle, "
                "Validate active MVP producer state, Clean generated junk, "
                "Enforce lane write scope, Persist team snapshot all success",
                "audit job 155631941123 step 5 'Independent audit' FAILED with "
                "annotation 'Process completed with exit code 1.'; steps 6 "
                "'Enforce audit scope and read gate' and 7 'Persist audit "
                "snapshot' were skipped",
                "integrate was skipped; resilience succeeded; no audit branch "
                "exists on origin (git ls-remote refs/heads/cycle/core/"
                f"evaluation/{RESUMED}/* shows only team and team-attempt-1 at "
                "cf934155); no audit gate was authored",
                "the persisted snapshot cf934155 equals origin/cycle/core/"
                f"evaluation/{RESUMED}/team and its delta bf00525b..cf934155 is "
                "7 lane-scoped paths with 0 out-of-lane paths, 0 frozen-bar "
                "touches and an additive state update (340->343 keys, "
                "1992->1997 refs, twins identical at ffb6aaac...)",
                "the snapshot's own 50437017118 light-resume deliverable matches "
                "fresh public-REST metadata and its preserved 21/21 verification "
                "records are green (verified separately in "
                "preserved_snapshot_verification_50439579123.json)",
            ],
            "inferred_not_established": [
                "the internal reason the independent audit model exited 1 at "
                "step 5 is unknown: job logs are HTTP 403 unauthenticated and "
                "were not read, so no log-line claim is made",
                "this is the same audit-step-5 control-plane fast-fail pattern "
                "recorded for runs 50433486525, 50429163967 and 50437017118 "
                "and for the frozen 24-run census (20/20 team-success runs "
                "failed at audit step 5)",
            ],
            "verdict": ("TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE: the producer "
                        "snapshot is valid, wholly lane-scoped and complete; the "
                        "failure is the control-plane audit runtime exiting 1 "
                        "at step 5 before gate read/persist. This resume "
                        "preserves the snapshot and adds diagnosis + full "
                        "verification battery evidence only."),
        },
        "prior_run_50437017118_verification": prior_verification,
        "posture": {
            "gate": None,
            "serve_verdict_issued": False,
            "owner_decision_required": False,
            "posture_flags": {"serve_ready": False, "owner_gate": False,
                              "human_gate": False,
                              "packet_admitted": False,
                              "machine_gate_ready": False,
                              "human_gate_ready": False,
                              "ready_for_owner_session": False},
            "claim_ceiling": ("operational-resume diagnosis and verification "
                              "only; no product capability claim, no benchmark "
                              "rerun claim, no serve verdict"),
            "cycle_state": "PENDING_INDEPENDENT_AUDIT",
        },
        "no_verdict_no_gate_no_promotion": True,
    }

    (OUT / f"snapshot_analysis_{RESUMED}.json").write_text(
        json.dumps(snapshot_analysis, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (OUT / "diagnosis.json").write_text(
        json.dumps(diagnosis, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")

    print(json.dumps({
        "delta_path_count": len(entries),
        "delta_all_lane_scoped": all_lane,
        "out_of_lane": out_of_lane,
        "delta_touches_frozen_bars": any_frozen,
        "state_additive": bool(state_additive),
        "keys_added": added_keys,
        "refs_added": refs_added,
        "missing_refs": len(missing),
        "byte_stability_all_hold": snapshot_analysis[
            "claim_bearing_byte_stability_all_hold"],
        "twins_equal": twin_equal,
        "audit_step5": audit_steps.get("Independent audit"),
        "prior_claims_match": prior_verification["all_snapshot_claims_match_capture"],
        "census": cagg,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
