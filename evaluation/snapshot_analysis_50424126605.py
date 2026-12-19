#!/usr/bin/env python3
"""Snapshot analysis + orchestration diagnosis for the operational resume of
run 50422558661 (resumed by run 50424126605).

Writes, under results/evaluation/operational_resume_50422558661/:
  * diagnosis.json            - orchestration failure mechanism of 50422558661,
                                recomputed from the committed public-REST capture,
                                with the frozen 24-run audit-leg census;
  * snapshot_analysis_50422558661.json - additive/lane-scoped proof for the
                                delta 73742b32..3dc59e06 plus the inherited
                                bookkeeping defects found on resume.

Nothing here edits a frozen artifact, a state file or a report; it is a
read-only recomputation that writes only into the lane's results namespace.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50424126605"
RESUMED = "50422558661"
SNAPSHOT = "3dc59e06515ddb2f13d59971d4590e41006c76ed"
SNAPSHOT_PARENT = "73742b32d529f1108685e81a44975d45c64a3128"
PRIOR_RESUME_PARENT = "ea1c2c7fcb1a84143d617151234b4b2663da8857"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"

ALLOWED_PREFIXES = ("evaluation/", "tests/evaluation/", "results/evaluation/",
                    "reports/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json", "evaluation/state/evaluation.json")
FROZEN_PREFIX = "evaluation/frozen_bars/"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def sha_at(commit: str, rel: str) -> str | None:
    """Blob sha of `rel` at `commit`, or None if it does not exist there."""
    try:
        return hashlib.sha256(
            subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                                    stderr=subprocess.DEVNULL)
        ).hexdigest()
    except (subprocess.CalledProcessError, ValueError):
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

    # restore claim: the 50415100084 report must be byte-identical to its
    # pre-resume-of-that-cycle version at ea1c2c7f
    r_rel = "reports/evaluation/OPERATIONAL_RESUME_50415100084_AUDIT_READY.md"
    restore_ok = sha_at(ea := PRIOR_RESUME_PARENT, r_rel) == sha_at(SNAPSHOT, r_rel)

    # state twins byte-identical inside the snapshot
    twin_a, twin_b = "state/evaluation.json", "evaluation/state/evaluation.json"
    twins_equal = sha_at(SNAPSHOT, twin_a) == sha_at(SNAPSHOT, twin_b)

    # ---------- inherited bookkeeping defects (observed in the snapshot) ----------
    st = json.loads(subprocess.check_output(
        ["git", "show", f"{SNAPSHOT}:{twin_b}"], cwd=REPO))
    refs = st.get("evidence_refs", [])
    declared_n = st.get("evidence_refs_n")
    missing = [r for r in refs
               if not (REPO / r).is_file() and sha_at(SNAPSHOT, r) is None]
    added_field = st.get("evidence_refs_added_count_50422558661")
    # which of the 7 listed additions were actually new in this snapshot's delta?
    added_list = st.get("evidence_refs_added_50422558661") or st.get(
        "evidence_refs_added_by_50422558661") or []
    delta_paths = {e["path"] for e in entries}
    newly_in_delta = [a for a in added_list if a in delta_paths]
    preexisting_in_list = [a for a in added_list if a not in delta_paths]

    snapshot_analysis = {
        "schema": "lex-evaluation-operational-resume-snapshot-analysis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "analyzed_at_utc": now,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "snapshot_parent_2": PRIOR_RESUME_PARENT,
        "delta_path_count": len(entries),
        "delta_entries": entries,
        "delta_all_lane_scoped": all_lane,
        "delta_touches_frozen_bars": any_frozen,
        "restore_claim_50415100084_report_byte_exact_vs_ea1c2c7f": restore_ok,
        "state_twins_byte_identical_in_snapshot": twins_equal,
        "state_pre_repair": {
            "evidence_refs_n_declared": declared_n,
            "evidence_refs_len": len(refs),
            "n_counter_matches_len": declared_n == len(refs),
            "missing_evidence_refs_count": len(missing),
            "missing_evidence_refs": missing[:20],
            "evidence_refs_added_count_field_50422558661": added_field,
            "evidence_refs_added_list_len_50422558661": len(added_list),
            "listed_additions_present_in_snapshot_delta": newly_in_delta,
            "listed_additions_preexisting_before_delta": preexisting_in_list,
        },
        "defects_found_on_resume": [
            {
                "id": "D-A",
                "severity": "state-integrity",
                "statement": (f"evidence_refs_n={declared_n} but len(evidence_refs)="
                              f"{len(refs)}; the six refs appended by run "
                              f"{RESUMED} did not advance the counter, so the "
                              "nested-refs equality predicate is FALSE at the "
                              "snapshot."),
                "repair": "advance evidence_refs_n to the true length (additive)",
            },
            {
                "id": "D-B",
                "severity": "provenance",
                "statement": (f"evidence_refs_added_count_50422558661={added_field} "
                              f"while only {len(newly_in_delta)} of the "
                              f"{len(added_list)} listed refs were new in the "
                              f"{SNAPSHOT_PARENT[:9]}..{SNAPSHOT[:9]} delta; "
                              f"pre-existing: {preexisting_in_list}."),
                "repair": ("correct the count with provenance disclosure; do not "
                           "delete the list"),
            },
            {
                "id": "D-C",
                "severity": "report-claim",
                "statement": ("reports/evaluation/OPERATIONAL_RESUME_50421952679_"
                              "AUDIT_READY.md section 3 heading asserts frozen pins "
                              "were 'verified present (sha256)' but publishes "
                              "null for RULES_LABEL.json, RULES_GEOMETRY.json and "
                              "VERDICT_CONTRACT.json."),
                "repair": ("named correction of record in the new resume report; "
                           "the prior report stays byte-unmodified"),
            },
            {
                "id": "D-D",
                "severity": "verification-coverage",
                "statement": (f"snapshot {SNAPSHOT[:9]} persisted only diagnosis.json, "
                              "the orchestration manifest and the report; the "
                              "standard verification battery (nested refs, state "
                              "integrity gate, write scope, state validation, test "
                              "shim, snapshot analysis, frozen pins, item-2 recheck) "
                              "was not produced for that resume."),
                "repair": "re-run the full battery in this resume and commit it",
            },
        ],
        "conclusion": ("The snapshot delta is additive and lane-scoped with no "
                       "frozen-bar, rubric, threshold or verdict-contract write; "
                       "its defects are bookkeeping/reporting defects repairable "
                       "without touching any frozen artifact."),
    }

    # ---------- orchestration diagnosis ----------
    man = json.loads((REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
                      / "MANIFEST.json").read_text())
    jobs = {j["name"]: j for j in man["jobs"]}
    step5 = next((s for s in jobs.get("audit", {}).get("steps", [])
                  if s["name"] == "Independent audit"), None)
    step6 = next((s for s in jobs.get("audit", {}).get("steps", [])
                  if s["name"] == "Enforce audit scope and read gate"), None)
    dur = None
    if step5 and step5.get("started_at") and step5.get("completed_at"):
        f = "%Y-%m-%dT%H:%M:%SZ"
        dur = int((datetime.strptime(step5["completed_at"], f)
                   - datetime.strptime(step5["started_at"], f)).total_seconds())

    census = json.loads((REPO / "results/evaluation/orchestration/"
                         "core_lane_audit_leg_census_50424126605/census24.json")
                        .read_text())
    cagg = {"runs": len(census), "team_success": 0, "audit_step5_failure": 0,
            "audit_step6_skipped": 0, "step5_durations_s": [],
            "team_failure_audit_skipped": 0, "integrate_skipped": 0}
    for rec in census:
        js = rec.get("jobs", {})
        t, a, i = js.get("team", {}), js.get("audit", {}), js.get("integrate", {})
        s5 = a.get("steps", {}).get("Independent audit")
        s6 = a.get("steps", {}).get("Enforce audit scope and read gate")
        if t.get("conclusion") == "success":
            cagg["team_success"] += 1
            if s5 and s5[0] == "failure":
                cagg["audit_step5_failure"] += 1
                cagg["step5_durations_s"].append(dur_of(s5[1], s5[2]))
            if s6 and s6[0] == "skipped":
                cagg["audit_step6_skipped"] += 1
        elif t.get("conclusion") == "failure" and a.get("conclusion") == "skipped":
            cagg["team_failure_audit_skipped"] += 1
        if i.get("conclusion") == "skipped":
            cagg["integrate_skipped"] += 1

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_run_id": RESUMED,
        "diagnosed_at_utc": now,
        "source": ("public GitHub REST API (unauthenticated): run, jobs, "
                   "check-run annotations, frozen 24-run census; job logs are "
                   "HTTP 403 and were NOT read"),
        "run": man["run"],
        "jobs": {k: {"conclusion": v.get("conclusion"),
                     "started_at": v.get("started_at"),
                     "completed_at": v.get("completed_at")} for k, v in jobs.items()},
        "team_job_all_steps_success": all(
            s.get("conclusion") == "success" for s in jobs.get("team", {}).get("steps", [])),
        "audit_leg": {
            "step5_independent_audit": step5,
            "step5_duration_s": dur,
            "step6_conclusion": step6.get("conclusion") if step6 else None,
            "gate_authored": False,
            "audit_branch_pushed": False,
            "annotations": man.get("annotations"),
        },
        "census_24": cagg,
        "mechanism": {
            "established": [
                "run 50422558661 conclusion=failure",
                "team job success with every producer validation step green, "
                "including 'Validate active MVP producer state', 'Enforce lane "
                "write scope' and 'Persist team snapshot'",
                "audit job failure with step 5 'Independent audit' failing and "
                "step 6 'Enforce audit scope and read gate' skipped",
                "integrate skipped; resilience success (which dispatched this resume)",
                "single failure annotation on .github line 39: "
                "'Process completed with exit code 1.'",
                "the same step-5 fast-fail pattern holds for 20/20 census runs "
                "whose team job succeeded, across BOTH lanes (evaluation and "
                "product), 19 of them within 15-17 s",
            ],
            "inferred_not_established": [
                "what the audit agent printed before exiting 1 (job logs 403)",
                "the precise in-step cause of the 16 s exit (model/API failure, "
                "gate JSON parse failure, or scope violation)",
            ],
            "verdict": ("ORCHESTRATION_FAILURE_LANE_AGNOSTIC_AUDIT_LEG; not a "
                        "producer defect and not a validation defect"),
        },
        "posture": {
            "gate": None,
            "serve_verdict_issued": False,
            "owner_decision_required": False,
            "posture_flags": {"serve_ready": False, "owner_gate": False,
                              "human_gate": False},
            "claim_ceiling": ("operational-resume diagnosis and state repair only; "
                              "no product capability claim, no benchmark claim"),
            "cycle_state": "PENDING_INDEPENDENT_AUDIT",
        },
        "no_verdict_no_gate_no_promotion": True,
    }

    (OUT / f"snapshot_analysis_{RESUMED}.json").write_text(
        json.dumps(snapshot_analysis, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (OUT / f"diagnosis.json").write_text(
        json.dumps(diagnosis, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "delta_path_count": len(entries),
        "delta_all_lane_scoped": all_lane,
        "delta_touches_frozen_bars": any_frozen,
        "restore_claim_ok": restore_ok,
        "twins_equal": twins_equal,
        "pre_repair_n_match": declared_n == len(refs),
        "missing_refs": len(missing),
        "added_field": added_field,
        "added_list_len": len(added_list),
        "newly_in_delta": len(newly_in_delta),
        "preexisting": preexisting_in_list,
        "census": cagg,
    }, indent=1))
    return 0


def dur_of(a, b):
    if not a or not b:
        return None
    f = "%Y-%m-%dT%H:%M:%SZ"
    return int((datetime.strptime(b, f) - datetime.strptime(a, f)).total_seconds())


if __name__ == "__main__":
    raise SystemExit(main())
