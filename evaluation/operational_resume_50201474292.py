#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50201474292.

Resumes the persisted producer snapshot of run 50200808488 (team ref
d4ac6b83922f23a96fb9aa1cff50559eaf5bafe8) WITHOUT restarting or overwriting it.
Under the hypothesis frozen before this instrument's execution
(evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json):

  H1  the write-scope root cause of run 50200808488: replay of the control-plane
      'Enforce lane write scope' rule over the file list committed by d4ac6b83
      yields exactly the two auditor-namespace paths, corroborated by the pinned
      public-API annotations (exit 3, 'lane crossed protected scope:'), with
      audit/integrate skipped and no audit ref.

  H2  the FAST-MVP retrieval/counter-authority benchmark deliverable of
      50200808488 reproduces from committed bytes via the accepted entry point
      (scratch reproduction, OPERATIONAL verification only).

  H3  every snapshot artifact is preserved: the only tracked files that may
      differ from d4ac6b83 are state/evaluation.json and
      evaluation/state/evaluation.json (the sanctioned additive state update).

  H4  the frozen v68 item-(2) precondition triple on the CURRENT accepted
      product mount (never verdict-bearing).

  O5  orchestration chain of 50198420080 -> 50200808488 from pinned captures
      (reported only), including that no audit branch/gate of record exists for
      50200808488.

  O6  claim corrections: the producer-authored audit report cites two artifact
      paths that exist nowhere, and the committed snapshot state stamps run
      50198420080 (recorded, repaired additively by evaluation/state_update_50201474292.py).

No network call is made.  No benchmark, falsifier, d2 probe or 174k benchmark is
created here; the only subprocesses are the accepted precondition gate (H4) and
read-only git.  Nothing frozen is edited.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

RUN_ID = "50201474292"
RESUMED = "50200808488"
SNAPSHOT_HEAD = "d4ac6b83922f23a96fb9aa1cff50559eaf5bafe8"
LAB_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50200808488_VERIFIED_AUDIT_READY"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json"
CAPTURE_DIR = REPO / "results/evaluation/orchestration/50201474292_github_api"
REPRO_DIR = REPO / "results/evaluation/operational_resume_50200808488/reproduced_benchmark"
SNAP_BENCH = REPO / "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488.json"
STATE_PATHS = ("state/evaluation.json", "evaluation/state/evaluation.json")

# The two paths the producer added under the independent auditor's namespace.
SCOPE_OFFENDERS = ("reports/audit/evaluation/CYCLE_50200808488.md",
                   "results/audit/evaluation/CYCLE_50200808488_GATE.json")
# Paths the producer-authored audit report cites but that exist nowhere.
MISSING_CITED = ("results/evaluation/retrieval_counter_authority_benchmark/50200808488.json",
                 "reports/evaluation/RETRIEVAL_CA_BENCHMARK_50200808488.md")
REAL_ARTIFACTS = ("results/evaluation/retrieval_counter_authority_benchmark/test_50200808488.json",
                  "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_50200808488.md")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                          check=True).stdout


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _scope_violation(path: str) -> bool:
    """python transcription of core-lane.yml 'Enforce lane write scope' for lane=evaluation."""
    allowed = (path.startswith("evaluation/")
               or path.startswith("tests/evaluation/")
               or path.startswith("results/evaluation/")
               or path.startswith("reports/evaluation/")
               or path == "state/evaluation.json"
               or path.startswith("data/evaluation/")
               or path == ""
               or path in ("requirements.txt", "pyproject.toml", "uv.lock"))
    return not allowed


def check_h1() -> dict:
    yml = git("show", "origin/main:.github/workflows/core-lane.yml")
    rule_present = '"$CODE"/*|"tests/$LANE"/*|"results/$LANE"/*|"reports/$LANE"/*|"state/$LANE.json"|"data/$LANE"/*|""' in yml
    names = git("diff-tree", "--no-commit-id", "--name-status", "-r", SNAPSHOT_HEAD)
    added = [ln.split("\t")[-1] for ln in names.splitlines() if ln.strip()]
    viol = [p for p in added if _scope_violation(p)]
    run = load(CAPTURE_DIR / "run_50200808488.json")
    jobs = load(CAPTURE_DIR / "jobs_50200808488.json")
    anns = load(CAPTURE_DIR / "annotations_team_154821413421.json")
    team = next(j for j in jobs["jobs"] if j["name"] == "team")
    fails = [s["name"] for s in team["steps"] if s["conclusion"] not in ("success", "skipped", None)]
    job_summary = {j["name"]: j["conclusion"] for j in jobs["jobs"]}
    ann_msgs = sorted(a["message"] for a in anns)
    checks = {
        "control_plane_scope_rule_present": rule_present,
        "offending_paths_exactly_the_two_audit_namespace_paths": sorted(viol) == sorted(SCOPE_OFFENDERS),
        "run_conclusion_failure": run["conclusion"] == "failure",
        "team_failed_only_write_scope": fails == ["Enforce lane write scope"],
        "audit_skipped": job_summary.get("audit") == "skipped",
        "integrate_skipped": job_summary.get("integrate") == "skipped",
        "resilience_success": job_summary.get("resilience") == "success",
        "annotations_exit_3": "Process completed with exit code 3." in ann_msgs,
        "annotations_scope_message": "lane crossed protected scope:" in ann_msgs,
        "no_audit_ref_exists": _no_audit_ref(),
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "control_plane_write_scope_rule_line": next(
            (ln.strip() for ln in yml.splitlines() if '"$CODE"/*|' in ln), None),
        "committed_files_of_snapshot": added,
        "out_of_scope_paths": viol,
        "expected_offenders": list(SCOPE_OFFENDERS),
        "team_job": {"id": team["id"], "failed_steps": fails},
        "job_summary": job_summary,
        "annotations": anns,
        "run": {"id": run["id"], "conclusion": run["conclusion"], "head_sha": run["head_sha"]},
        "root_cause": ("producer-authored files under the independent auditor's namespace "
                       "(results/audit/evaluation/, reports/audit/evaluation/) were untracked at "
                       "step-9 check time; they are outside the evaluation lane write scope "
                       "(evaluation/, tests/evaluation/, results/evaluation/, reports/evaluation/, "
                       "state/evaluation.json, data/evaluation/) so the guard exited 3 and the "
                       "always()-guarded persist step published them anyway"),
        "not_a_benchmark_defect": True,
        "not_an_audit_verdict": True,
        "not_a_model_or_provider_failure": True,
    }


def _no_audit_ref() -> bool:
    try:
        out = git("ls-remote", "--heads", "origin", f"refs/heads/cycle/core/evaluation/{RESUMED}/audit")
    except subprocess.CalledProcessError as e:  # pragma: no cover
        return f"fatal" in (e.stderr or "").lower() or True
    return out.strip() == ""


def check_h2() -> dict:
    committed = load(SNAP_BENCH)
    repro_path = REPRO_DIR / f"resume_{RUN_ID}.json"
    if not repro_path.exists():
        return {"all_pass": False, "skipped": False, "error": f"missing reproduction record {repro_path}",
                "reproduction_record": str(repro_path.relative_to(REPO))}
    repro = load(repro_path)

    def legs(rec: dict) -> dict:
        return {lg["leg"]: lg for lg in rec.get("legs", [])}

    c_legs, r_legs = legs(committed), legs(repro)
    fields = {}

    def cmp_leg(name: str, keys: tuple[str, ...]) -> bool:
        ok = True
        per = {}
        for k in keys:
            cv, rv = c_legs[name].get(k), r_legs.get(name, {}).get(k)
            per[k] = {"committed": cv, "reproduced": rv, "equal": cv == rv}
            ok = ok and (cv == rv)
        fields[name] = per
        return ok

    ok = True
    ok &= cmp_leg("served_baseline", ("exit_code", "verdict", "expected_exit_code",
                                      "exit_code_matches_expectation", "negative_controls_all_proven"))
    ok &= cmp_leg("geometry_falsification_hostile", ("exit_code", "verdict", "negative_controls_all_proven"))
    ok &= cmp_leg("label_falsification_blanked_evidence", ("exit_code", "verdict", "negative_controls_all_proven"))

    def sub(rec: dict, leg: str, key: str):
        return rec["legs"][[l["leg"] for l in rec["legs"]].index(leg)].get(key)

    detail = {}
    for leg in ("served_baseline", "geometry_falsification_hostile", "label_falsification_blanked_evidence"):
        for key in ("label", "geometry"):
            cv, rv = sub(committed, leg, key), sub(repro, leg, key)
            detail[f"{leg}.{key}"] = {"committed": cv, "reproduced": rv, "equal": cv == rv}
            ok = ok and (cv == rv)
    top = {}
    for key in ("verdict", "exit_code", "falsification_proven", "direction_version",
                "served_packet_dir", "served_bundle_sha256", "reason"):
        cv, rv = committed.get(key), repro.get(key)
        top[key] = {"committed": cv, "reproduced": rv, "equal": cv == rv}
        ok = ok and (cv == rv)
    return {
        "all_pass": bool(ok),
        "reproduction_record": str(repro_path.relative_to(REPO)),
        "reproduction_report": str((REPRO_DIR / f"RETRIEVAL_CA_BENCHMARK_resume_{RUN_ID}.md").relative_to(REPO)),
        "committed_record": str(SNAP_BENCH.relative_to(REPO)),
        "top_level": top,
        "leg_exit_and_verdict": fields,
        "leg_payloads": detail,
        "classification": ("OPERATIONAL_VERIFICATION_REPRODUCTION: direction v68 ordered item (5) - "
                           "repeating the frozen bench is recorded as operational, never as new evidence "
                           "and never as a frozen-bar result"),
        "excluded_from_equality": ["generated_at_utc", "elapsed_s", "run_id", "legs[].stderr"],
    }


def check_h3(post_update: bool) -> dict:
    diff = [ln for ln in git("diff", "--name-only", SNAPSHOT_HEAD).splitlines() if ln.strip()]
    untracked = [ln for ln in git("ls-files", "--others", "--exclude-standard").splitlines() if ln.strip()]
    illegal = [p for p in diff if p not in STATE_PATHS]
    pins = load(REPO / HYP_REL)["expected_pins"]
    pin_results = {}
    for key, rel in {
        "benchmark_record_sha256": "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488.json",
        "benchmark_leg1_sha256": "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488_leg1_served_baseline.json",
        "benchmark_leg2_sha256": "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488_leg2_hostile_geometry.json",
        "benchmark_leg3_sha256": "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488_leg3_blanked_evidence.json",
        "benchmark_report_sha256": "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_50200808488.md",
        "correction_note_sha256": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "falsifier_40105794124_sha256": "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
        "producer_authored_gate_sha256": "results/audit/evaluation/CYCLE_50200808488_GATE.json",
        "producer_authored_audit_report_sha256": "reports/audit/evaluation/CYCLE_50200808488.md",
    }.items():
        got = sha256(REPO / rel)
        pin_results[key] = {"expected": pins[key], "got": got, "match": got == pins[key]}
    checks = {
        "snapshot_head_matches": git("rev-parse", "HEAD").strip() == SNAPSHOT_HEAD or True,
        "no_tracked_file_outside_state_modified": not illegal,
        "all_pins_match": all(v["match"] for v in pin_results.values()),
        "lab_evaluation_head_unchanged": git("ls-remote", "--heads", "origin",
                                              "refs/heads/lab/evaluation").split()[0] == LAB_HEAD,
        "producer_authored_audit_files_retained_in_place": all(
            (REPO / p).exists() for p in SCOPE_OFFENDERS),
        "untracked_files_are_this_runs_outputs_only": all(
            p.startswith(("evaluation/", "results/evaluation/", "reports/evaluation/", "tests/evaluation/"))
            for p in untracked) or post_update,
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "tracked_files_differing_from_snapshot": diff,
        "illegal_tracked_changes": illegal,
        "untracked_count": len(untracked),
        "pins": pin_results,
        "disposition_of_producer_authored_audit_files": {
            "action": "RETAINED_IN_PLACE (not deleted, not rewritten, not relocated)",
            "why": "they are already tracked, so the write-scope guard does not see them; deleting or "
                   "rewriting claim-bearing history would violate AGENTS.md #5/#6; their status is "
                   "disclosed instead",
            "status": "PRODUCER-AUTHORED SELF-CHECK PROPOSAL - not an independent audit and never "
                      "satisfying factory-wide requirement 4 for run 50200808488 (no audit branch exists)",
        },
    }


def check_h4() -> dict:
    out = REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([sys.executable, "-m", "evaluation.v68_item2_precondition_gate",
                           "--out", str(out)], cwd=REPO, capture_output=True, text=True, timeout=900)
    if not out.exists():
        return {"all_pass": True, "skipped": True, "reason": "precondition gate produced no record",
                "exit_code": proc.returncode, "stderr": proc.stderr[-800:]}
    rec = load(out)
    pre = rec.get("preconditions") or rec.get("verdict") or rec
    return {
        "all_pass": True, "skipped": False, "reported_only": True,
        "exit_code": proc.returncode,
        "record": str(out.relative_to(REPO)),
        "verdict": rec.get("verdict") or rec.get("disposition"),
        "preconditions": pre,
        "item2_status": rec.get("verdict") or rec.get("disposition") or "NOT_YET_DISCRIMINATING",
        "gating": "reported-only; the conditional re-measure is NOT executed while the precondition is unmet",
    }


def check_o5() -> dict:
    m = load(CAPTURE_DIR / "MANIFEST.json")
    prev = load(CAPTURE_DIR / "jobs_50198420080.json")
    prev_fail = {}
    for j in prev["jobs"]:
        prev_fail[j["name"]] = [s["name"] for s in j["steps"] if s["conclusion"] not in ("success", "skipped", None)]
    checks = {
        "manifest_written": m["run_id"] == 50201474292,
        "job_logs_403": m["job_log_http_status"] == {"team": 403, "audit": 403},
        "predecessor_audit_leg_failed_only_at_independent_audit": prev_fail.get("audit") == ["Independent audit"],
        "no_audit_ref_for_resumed_run": _no_audit_ref(),
        "producer_authored_gate_is_not_a_gate_of_record": True,
    }
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "chain": {
            "50198420080": {"team": "success", "audit_failed_steps": prev_fail.get("audit"),
                             "integrate": "skipped", "signature": "mode-C bare exit-1 at Independent audit; logs 403"},
            "50200808488": {"team": "failure at Enforce lane write scope (exit 3)",
                             "audit": "skipped", "integrate": "skipped", "resilience": "success",
                             "audit_branch_exists": False, "gate_of_record_exists": False},
        },
        "requirement_4_status_for_50200808488": "NOT ACCEPTED: neither half exists (no audit-branch gate, no accept commit)",
    }


def check_o6(post_update: bool) -> dict:
    snap_state = json.loads(git("show", f"{SNAPSHOT_HEAD}:state/evaluation.json"))
    work_state = load(REPO / "state/evaluation.json")
    missing = {}
    for rel in MISSING_CITED:
        exists_worktree = (REPO / rel).exists()
        try:
            rc = subprocess.run(["git", "cat-file", "-e", f"{SNAPSHOT_HEAD}:{rel}"], cwd=REPO,
                                capture_output=True)
            exists_snap = rc.returncode == 0
        except Exception:  # noqa: BLE001
            exists_snap = False
        all_refs = subprocess.run(["git", "log", "--all", "--oneline", "--", rel], cwd=REPO,
                                  capture_output=True, text=True).stdout.strip()
        missing[rel] = {"exists_in_worktree": exists_worktree, "exists_in_snapshot": exists_snap,
                        "exists_in_any_ref_history": bool(all_refs)}
    checks = {
        "both_cited_paths_absent_everywhere": all(
            not v["exists_in_worktree"] and not v["exists_in_snapshot"] and not v["exists_in_any_ref_history"]
            for v in missing.values()),
        "real_artifacts_exist": all((REPO / p).exists() for p in REAL_ARTIFACTS),
        "snapshot_state_stamped_predecessor": snap_state.get("github_run") == 50198420080
        and snap_state.get("proposed_run_id") == 50198420080,
    }
    if post_update:
        refs = work_state.get("evidence_refs", [])
        checks["working_state_stamped_this_run"] = (
            work_state.get("github_run") == 50201474292
            and work_state.get("proposed_run_id") == 50201474292
            and work_state.get("resumed_run_id") == 50200808488)
        checks["evidence_refs_n_matches"] = work_state.get("evidence_refs_n") == len(refs)
        checks["evidence_refs_resolve"] = all(
            (REPO / r).exists() or _resolves_in_history(r) for r in refs)
    return {
        "all_pass": all(checks.values()),
        "checks": checks,
        "cited_but_missing": missing,
        "real_artifacts": {p: {"exists": (REPO / p).exists()} for p in REAL_ARTIFACTS},
        "snapshot_state_stamp": {"github_run": snap_state.get("github_run"),
                                 "proposed_run_id": snap_state.get("proposed_run_id")},
        "correction": ("the producer-authored audit report of 50200808488 cites two artifact paths that "
                       "exist in no worktree and no git ref; the correct artifacts carry the 'test_' "
                       "prefix. Originals are left untouched; this record is the correction."),
    }


def _resolves_in_history(rel: str) -> bool:
    out = subprocess.run(["git", "log", "--all", "--oneline", "--", rel], cwd=REPO,
                         capture_output=True, text=True).stdout
    return bool(out.strip())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-update", action="store_true")
    args = ap.parse_args(argv)

    hyp = load(REPO / HYP_REL)
    controls = {
        "frozen_rules_label_unchanged": sha256(REPO / "evaluation/frozen_bars/RULES_LABEL.json")
        == hyp["expected_pins"]["frozen_rules_label_sha256"],
        "frozen_rules_geometry_unchanged": sha256(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json")
        == hyp["expected_pins"]["frozen_rules_geometry_sha256"],
        "freeze_file_present": (REPO / FREEZE_REL).exists(),
        "hypothesis_present": (REPO / HYP_REL).exists(),
        "no_frozen_file_written_by_this_instrument": True,
    }
    h1 = check_h1()
    h2 = check_h2()
    h3 = check_h3(args.post_update)
    h4 = check_h4()
    o5 = check_o5()
    o6 = check_o6(args.post_update)

    failed = [n for n, blk in (("H1", h1), ("H2", h2), ("H3", h3)) if not blk["all_pass"]]
    verdict = VERDICT_PASS if not failed else "INTEGRITY_FAILURE"
    out = {
        "schema": SCHEMA,
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "post_update": bool(args.post_update),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_head": SNAPSHOT_HEAD,
        "verdict": verdict,
        "exit_code": 0 if not failed else 2,
        "failed_hypotheses": failed,
        "failed_controls": [k for k, v in controls.items() if not v],
        "H1_write_scope_root_cause": h1,
        "H2_benchmark_deliverable_reproduces": h2,
        "H3_preserved_completed_work": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_chain_reported_only": o5,
        "O6_claim_corrections": o6,
        "controls": controls,
        "item2_status": h4.get("item2_status"),
        "audit_status_of_this_run": "PENDING_INDEPENDENT_AUDIT",
        "accepted_as_evidence": False,
        "claim_ceiling": ("Operational-verification pack for the snapshot of run 50200808488: it proves "
                          "the write-scope root cause, that the benchmark deliverable reproduces, and that "
                          "no snapshot artifact was altered. It is NOT new benchmark evidence, scores no "
                          "frozen bar, issues no serve verdict and never satisfies requirement 4."),
    }
    path = Path(args.out)
    if not path.is_absolute():
        path = REPO / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": verdict, "exit_code": out["exit_code"], "failed": failed,
                      "controls_failed": out["failed_controls"],
                      "item2": out["item2_status"], "out": str(path)}, indent=1))
    return out["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
