#!/usr/bin/env python3
"""Snapshot analysis + orchestration diagnosis for the operational resume of
run 50432451181 (resumed by run 50433486525).

Writes, under results/evaluation/operational_resume_50432451181/:
  * diagnosis.json                        - honest failure diagnosis of
                                            50432451181 (workflow step 9 write
                                            scope exit 3 from out-of-lane root
                                            resume_report.py), plus the true
                                            50429163967 audit-step-5 failure
                                            recorded from public REST to
                                            supersede stale snapshot artifacts;
  * snapshot_analysis_50432451181.json    - delta b317f438..e643cf9b analysis
                                            (NOT all lane-scoped: resume_report.py
                                            out of lane), claim-bearing byte
                                            stability and state health at the
                                            snapshot.

Read-only with respect to state, reports and frozen artifacts.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50433486525"
RESUMED = "50432451181"
PRIOR = "50429163967"
SNAPSHOT = "e643cf9b52c90fbaf253242f374564521ba24e89"
SNAPSHOT_PARENT = "b317f438c6c602b6c1b14a1149565605cf297411"
SNAPSHOT_PARENT_2 = "4dfd094b3c487d98f127dfda436a78b77daaf8df"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                    "reports/evaluation/", "data/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json",)
FROZEN_PREFIX = "evaluation/frozen_bars/"

BENCHMARK_PATHS = [
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg1_served_baseline.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg2_hostile_geometry.json",
    "results/evaluation/retrieval_counter_authority_benchmark/50432451181_leg3_blanked_evidence.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50432451181.md",
]
STALE_ARTIFACT_PATHS = [
    "reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md",
    "results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json",
    "results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json",
    "results/evaluation/operational_resume_50429163967/write_scope_50424126605_final.json",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def sha_at(commit: str, rel: str) -> str | None:
    try:
        return hashlib.sha256(
            subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                                    stderr=subprocess.DEVNULL)
        ).hexdigest()
    except (subprocess.CalledProcessError, ValueError):
        return None


def blob_at(commit: str, rel: str) -> bytes | None:
    try:
        return subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                                       stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return None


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
        })
    all_lane = all(e["lane_scoped"] for e in entries)
    any_frozen = any(e["touches_frozen_bars"] for e in entries)
    out_of_lane = [e["path"] for e in entries if not e["lane_scoped"]]

    stable_paths = [
        "reports/evaluation/OPERATIONAL_RESUME_50421952679_AUDIT_READY.md",
        "reports/evaluation/OPERATIONAL_RESUME_50422558661_AUDIT_READY.md",
        "reports/evaluation/OPERATIONAL_RESUME_50424126605_AUDIT_READY.md",
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "results/evaluation/counter_authority_falsify_v68/68.json",
        "results/evaluation/operational_resume_50424126605/final_checks_50429163967.json",
        "evaluation/frozen_bars/RULES_LABEL.json",
        "evaluation/frozen_bars/RULES_GEOMETRY.json",
        "evaluation/frozen_bars/VERDICT_CONTRACT.json",
    ]
    stability = {p: {"before": sha_at(SNAPSHOT_PARENT, p),
                     "after": sha_at(SNAPSHOT, p)} for p in stable_paths}
    for v in stability.values():
        v["byte_stable"] = (v["before"] is not None and v["before"] == v["after"])

    twin_a, twin_b = "state/evaluation.json", "evaluation/state/evaluation.json"
    twins_equal = sha_at(SNAPSHOT, twin_a) == sha_at(SNAPSHOT, twin_b)
    state_sha = sha_at(SNAPSHOT, "state/evaluation.json")
    st = json.loads(blob_at(SNAPSHOT, twin_b))
    refs = st.get("evidence_refs", [])
    declared_n = st.get("evidence_refs_n")
    missing = [r for r in refs
               if not (REPO / r).is_file() and sha_at(SNAPSHOT, r) is None]

    # inspect the stale artifacts' internal claims from the snapshot bytes
    stale_claims = {}
    for rel in STALE_ARTIFACT_PATHS:
        raw = blob_at(SNAPSHOT, rel)
        claim = {"sha256_at_snapshot": sha_at(SNAPSHOT, rel),
                 "present_in_parent": sha_at(SNAPSHOT_PARENT, rel) is not None}
        if rel.endswith(".json") and raw:
            d = json.loads(raw)
            claim["produced_by_run_id"] = d.get("produced_by_run_id")
            claim["resumed_snapshot_run_id"] = d.get("resumed_snapshot_run_id")
            claim["snapshot_commit_if_any"] = d.get("snapshot_commit")
            claim["generated_at_utc"] = d.get("generated_at_utc")
            if "verdict" in d:
                claim["verdict"] = d.get("verdict")
            if "n_observed_paths" in d:
                claim["n_observed_paths"] = d.get("n_observed_paths")
                claim["paths"] = d.get("paths")
        elif raw:
            txt = raw.decode("utf-8", "replace")
            claim["states_false_quantum_diagnosis"] = "LEX_WORK_QUANTUM_EXPIRED" in txt
            claim["cites_snapshot_efd859b9"] = "efd859b9" in txt
            claim["cites_final_checks_50424126605"] = "final_checks_50424126605" in txt
        stale_claims[rel] = claim

    snapshot_analysis = {
        "schema": "lex-evaluation-operational-resume-snapshot-analysis/3",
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
        "delta_benchmark_artifact_paths": [p for p in BENCHMARK_PATHS
                                          if p in {e["path"] for e in entries}],
        "delta_stale_mislabeled_artifact_paths": [p for p in STALE_ARTIFACT_PATHS
                                                  if p in {e["path"] for e in entries}],
        "stale_artifact_internal_claims": stale_claims,
        "claim_bearing_byte_stability": stability,
        "claim_bearing_byte_stability_all_hold": all(
            v["byte_stable"] for v in stability.values()),
        "state_twins_byte_identical_in_snapshot": twins_equal,
        "state_sha256_at_snapshot": state_sha,
        "state_health_at_snapshot": {
            "evidence_refs_n_declared": declared_n,
            "evidence_refs_len": len(refs),
            "n_counter_matches_len": declared_n == len(refs),
            "missing_evidence_refs_count": len(missing),
            "missing_evidence_refs": missing[:20],
            "cycle_status": st.get("cycle_status"),
            "direction_version": st.get("direction_version"),
            "continue_recommended": st.get("continue_recommended"),
        },
        "defects_found_on_resume": [
            {
                "id": "D-OUT-OF-LANE-ROOT-SCRIPT",
                "class": "WRITE_SCOPE_VIOLATION_IN_SNAPSHOT",
                "artifact": "resume_report.py",
                "evidence": ("added at snapshot (sha256 "
                             f"{sha_at(SNAPSHOT, 'resume_report.py')}); outside "
                             "the workflow lane allow-list; the only out-of-lane "
                             "path in the snapshot delta"),
                "effect": ("team job step 9 'Enforce lane write scope' of run "
                           "50432451181 failed with exit 3 and annotation 'lane "
                           "crossed protected scope:'; step 10 then persisted it"),
                "repair": ("relocate byte-for-byte into the lane namespace with "
                           "RELOCATION_RECORD; no deletion"),
            },
            {
                "id": "D-STALE-MISLABELED-VERIFICATION-ARTIFACTS",
                "class": "FALSE_CLAIM_AND_WRONG_RUN_IDS",
                "artifacts": STALE_ARTIFACT_PATHS,
                "evidence": ("report + 3 JSONs generated during 50432451181 "
                             "carry prior-cycle constants: produced_by_run_id "
                             "50429163967 / resumed 50424126605, snapshot efd859b9, "
                             "rc-78 quantum diagnosis of 50429163967, and copied "
                             "state_validation/write_scope records for other runs; "
                             "actual 50429163967 failure was audit step 5 exit 1"),
                "repair": ("quarantine byte-exact inside the lane namespace with "
                           "RELOCATION_RECORD; superseded by this run's report "
                           "and true public-REST diagnosis"),
            },
        ],
        "conclusion": (
            "The snapshot delta is additive of 10 new files and touches no frozen "
            "bar and rewrites no prior claim-bearing artifact, but it is NOT wholly "
            "lane-scoped: one out-of-lane root file (resume_report.py) caused the "
            "step-9 write-scope failure, and one report + three verification JSONs "
            "under the resumed-id namespace are stale template copies with false "
            "claims and wrong run ids. The valid completed retrieval benchmark "
            "artifacts are preserved pending verification. State twins are "
            "identical and healthy at the snapshot (unchanged at c00ac08e); "
            "repair is performed by byte-exact relocation/quarantine only."),
    }

    # ---------- orchestration diagnosis ----------
    man = json.loads((REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
                      / "MANIFEST.json").read_text())
    man_prior = json.loads((REPO / f"results/evaluation/orchestration/{PRIOR}_github_api"
                            / "MANIFEST.json").read_text())
    jobs = {j["name"]: j for j in man["jobs"]}
    team = jobs.get("team", {})
    steps_ordered = [{"number": s.get("number"), "name": s.get("name"),
                      "conclusion": s.get("conclusion")}
                     for s in team.get("steps", [])]
    steps = {s["name"]: s for s in team.get("steps", [])}
    anns = man.get("annotations") or []
    scope_ann = [a for a in anns
                 if "protected scope" in (a.get("message") or "")
                 or "exit code 3" in (a.get("message") or "")]

    prior_jobs = {j["name"]: j for j in man_prior["jobs"]}
    prior_team_steps = {s["name"]: s.get("conclusion")
                        for s in prior_jobs.get("team", {}).get("steps", [])}
    prior_audit = prior_jobs.get("audit", {})
    prior_audit_steps = {s["name"]: s.get("conclusion")
                         for s in prior_audit.get("steps", [])}
    prior_anns = man_prior.get("annotations") or []

    census = json.loads((REPO / "results/evaluation/orchestration/"
                         f"core_lane_audit_leg_census_{RUN}/census24.json").read_text())
    cagg = {"runs": len(census), "team_success": 0, "team_quantum_or_failure": 0,
            "audit_skipped_on_team_failure": 0, "integrate_skipped": 0,
            "audit_step5_fast_fail_when_team_success": 0,
            "sample_note": ("inherited byte-for-byte from prior frozen census; "
                            "does not include runs 50429163967 or 50432451181")}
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
        "diagnosed_at_utc": now,
        "source": ("public GitHub REST API (unauthenticated): run, jobs, "
                   "check-run annotations; job logs are HTTP 403 and were NOT "
                   "read"),
        "run": man["run"],
        "jobs": {k: {"conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at")} for k, v in jobs.items()},
        "team_job_steps": {n: s.get("conclusion") for n, s in steps.items()},
        "team_job_steps_ordered": steps_ordered,
        "failure_leg": {
            "step": "9 Enforce lane write scope",
            "conclusion": steps.get("Enforce lane write scope", {}).get("conclusion"),
            "annotations": anns,
            "scope_annotations": scope_ann,
            "step6_run_lane_cycle": steps.get("Run lane cycle", {}).get("conclusion"),
            "step7_validate_state": steps.get(
                "Validate active MVP producer state", {}).get("conclusion"),
            "step8_clean_junk": steps.get("Clean generated junk", {}).get("conclusion"),
            "step9_write_scope": steps.get(
                "Enforce lane write scope", {}).get("conclusion"),
            "step10_persist_snapshot": steps.get(
                "Persist team snapshot", {}).get("conclusion"),
            "audit_job": jobs.get("audit", {}).get("conclusion"),
            "integrate_job": jobs.get("integrate", {}).get("conclusion"),
            "resilience_job": jobs.get("resilience", {}).get("conclusion"),
            "gate_authored": False,
            "audit_branch_pushed": False,
        },
        "census_inherited": cagg,
        "mechanism": {
            "established": [
                f"run {RESUMED} conclusion=failure, event=workflow_dispatch, "
                "head_sha=823fd698",
                "team job 155609054623 steps 1-8 and step 10 succeeded; step 9 "
                "'Enforce lane write scope' FAILED with check-run annotations "
                "'lane crossed protected scope:' and 'Process completed with "
                "exit code 3.' (exit 3 is the workflow's write-scope guard)",
                "audit and integrate jobs were skipped; resilience succeeded and "
                "dispatched this operational resume; step 10 'Persist team "
                "snapshot' (if: always()) persisted commit e643cf9b",
                "the snapshot delta b317f438..e643cf9b adds exactly 10 files and "
                "the only out-of-lane path is the root file resume_report.py "
                f"(sha256 {sha_at(SNAPSHOT, 'resume_report.py')})",
                "the snapshot also carries stale template report/JSON artifacts "
                "that mislabel prior run ids and diagnosis (details in "
                "snapshot_analysis_50432451181.json)",
                "the snapshot's valid completed retrieval/counter-authority "
                "benchmark artifacts are separate and not implicated in step 9",
            ],
            "inferred_not_established": [
                "the untracked root resume_report.py present in the team "
                "worktree at step 9 is the specific path listed in the step-9 "
                "'lane crossed protected scope:' error message (the message body "
                "is not in the annotations and job logs are HTTP 403 "
                "unauthenticated and were not read); the snapshot delta makes "
                "this the only candidate",
            ],
            "verdict": ("WORKFLOW_STEP_9_WRITE_SCOPE_FAILURE_CAUSED_BY_OUT_OF_LANE_"
                        "ROOT_SCRIPT_WITH_SNAPSHOT_PERSISTED; a genuine lane-scope "
                        "violation, not a control-plane audit-leg failure and not "
                        "a product measurement defect. This resume preserves the "
                        "valid benchmark work, relocates/quarantines the defects "
                        "and reproduces both workflow predicates."),
        },
        "prior_run_50429163967_true_diagnosis": {
            "why_recorded": ("the snapshot's report and 3 JSONs claim a stale "
                             "rc-78 quantum diagnosis for prior run 50429163967; "
                             "this block records the actual REST facts to "
                             "supersede it without editing historical bytes"),
            "run": man_prior["run"],
            "jobs": {k: {"conclusion": v.get("conclusion"),
                         "started_at": v.get("started_at"),
                         "completed_at": v.get("completed_at")}
                     for k, v in prior_jobs.items()},
            "team_job_steps": prior_team_steps,
            "audit_job_steps": prior_audit_steps,
            "annotations": prior_anns,
            "failure_leg": {
                "step": "5 Independent audit",
                "conclusion": prior_audit_steps.get("Independent audit"),
                "annotations": prior_anns,
                "step6_enforce_audit_scope": prior_audit_steps.get(
                    "Enforce audit scope and read gate"),
                "step7_persist_audit_snapshot": prior_audit_steps.get(
                    "Persist audit snapshot"),
                "team_job": prior_jobs.get("team", {}).get("conclusion"),
                "integrate_job": prior_jobs.get("integrate", {}).get("conclusion"),
                "resilience_job": prior_jobs.get("resilience", {}).get("conclusion"),
            },
            "snapshot_commit": SNAPSHOT_PARENT,
            "verdict": ("AUDIT_JOB_STEP_5_INDEPENDENT_AUDIT_FAILED_EXIT_1; "
                        "team job all steps success, integrate skipped, "
                        "resilience success. Dispatched run 50432451181 as the "
                        "operational resume; the snapshot's rc-78 quantum claim "
                        "for 50429163967 is FALSE (the rc-78 event belonged to "
                        "earlier run 50424126605)."),
        },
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
                              "rerun claim"),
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
        "byte_stability_all_hold": snapshot_analysis[
            "claim_bearing_byte_stability_all_hold"],
        "twins_equal": twins_equal,
        "n_match": declared_n == len(refs),
        "missing_refs": len(missing),
        "scope_annotations": len(scope_ann),
        "prior_audit_step5": prior_audit_steps.get("Independent audit"),
        "census": cagg,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
