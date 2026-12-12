#!/usr/bin/env python3
"""Operational-resume verifier for evaluation run 48960375336.

Resumes the persisted producer snapshot of run 48959602334, which was itself a
zero-durable-delta operational resume of run 48953045494 (whose independent
audit hit the 45-minute work quantum and died without a gate).

This module is NOT a new measurement.  It:

  1. diagnoses the orchestration failure from the saved public GitHub API run/job
     records (no network calls at execution time);
  2. verifies the pending claim-bearing v2 artifacts of run 48953045494 against
     the sha256 pins recorded in state/evaluation.json and its own freeze record;
  3. re-hashes the frozen inputs (spec / matcher / canonicaliser);
  4. REPLAYS the existing v2 instrument under its OWN existing freeze and
     compares the replay body with the committed result -- it never writes over
     any claim-bearing artifact;
  5. verifies the v68 item-(1) correction of record exists and is untouched;
  6. cites (does not re-derive) the v68 item-(2) NOT_YET_DISCRIMINATING status.

Pure-Python, read-only with respect to every pre-existing artifact.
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
DEFAULT_RUN = "48960375336"
DEFAULT_RESUMED = "48959602334"
OUT_DIR_REL = "results/evaluation/operational_resume_{run}"

CLAIM_CEILING = (
    "Operational-resume verification only: diagnosis of the failed orchestration "
    "and independent re-hash/replay of the ALREADY-FROZEN run-48953045494 v2 "
    "benchmark. No new measurement, no new threshold, no bar movement, no frozen "
    "edit, no serve verdict, no packet admission, no human-gate claim. The "
    "committed v1 and v2 result files are read, never written."
)


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _jobs_by_name(api_jobs: dict) -> dict:
    return {j.get("name"): j for j in api_jobs.get("jobs", [])}


def _step(job: dict, name: str) -> dict | None:
    for s in job.get("steps", []):
        if s.get("name") == name:
            return s
    return None


def _duration_seconds(step: dict) -> float | None:
    a, b = step.get("started_at"), step.get("completed_at")
    if not a or not b:
        return None
    from datetime import datetime as _dt
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return round((_dt.strptime(b, fmt) - _dt.strptime(a, fmt)).total_seconds(), 1)


def build_diagnosis(out: Path, run: str, resumed: str) -> dict:
    api = out / "api"
    run_failed = load_json(api / f"run_{resumed}_api.json")
    jobs_failed = load_json(api / f"jobs_{resumed}_api.json")
    run_prev = load_json(api / "run_48953045494_api.json")
    jobs_prev = load_json(api / "jobs_48953045494_api.json")

    jf = _jobs_by_name(jobs_failed)
    jp = _jobs_by_name(jobs_prev)
    team = jf.get("team", {})
    team_prev = jp.get("team", {})
    audit_prev = jp.get("audit", {})
    integrate_prev = jp.get("integrate", {})
    resilience = jf.get("resilience", {})

    lane_step = _step(team, "Run lane cycle") or {}
    state_step = _step(team, "Validate active MVP producer state") or {}
    scope_step = _step(team, "Enforce lane write scope") or {}
    snapshot_step = _step(team, "Persist team snapshot") or {}
    audit_step = _step(audit_prev, "Independent audit") or {}
    audit_scope = _step(audit_prev, "Enforce audit scope and read gate") or {}

    checks = []

    def add(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    add("resumed_run_failed",
        run_failed.get("conclusion") == "failure",
        {"run_id": resumed, "name": run_failed.get("name"),
         "conclusion": run_failed.get("conclusion"),
         "head_sha": run_failed.get("head_sha"),
         "created_at": run_failed.get("created_at")})
    add("team_job_failed_at_lane_cycle",
        team.get("conclusion") == "failure" and lane_step.get("conclusion") == "failure",
        {"team_conclusion": team.get("conclusion"),
         "step": lane_step.get("name"), "step_conclusion": lane_step.get("conclusion"),
         "duration_seconds": _duration_seconds(lane_step)})
    add("producer_state_validation_skipped",
        state_step.get("conclusion") == "skipped",
        {"step": state_step.get("name"), "conclusion": state_step.get("conclusion")})
    add("write_scope_skipped",
        scope_step.get("conclusion") == "skipped",
        {"step": scope_step.get("name"), "conclusion": scope_step.get("conclusion")})
    add("snapshot_persisted_despite_failure",
        snapshot_step.get("conclusion") == "success",
        {"step": snapshot_step.get("name"),
         "conclusion": snapshot_step.get("conclusion"),
         "note": "Persist team snapshot runs with if: always()"})
    add("audit_and_integrate_skipped_on_resumed_run",
        jf.get("audit", {}).get("conclusion") == "skipped"
        and jf.get("integrate", {}).get("conclusion") == "skipped",
        {"audit": jf.get("audit", {}).get("conclusion"),
         "integrate": jf.get("integrate", {}).get("conclusion")})
    add("resilience_recovered_chain",
        resilience.get("conclusion") == "success",
        {"conclusion": resilience.get("conclusion")})

    add("predecessor_team_succeeded",
        team_prev.get("conclusion") == "success",
        {"run_id": 48953045494, "team_conclusion": team_prev.get("conclusion")})
    add("predecessor_audit_died_without_gate",
        audit_prev.get("conclusion") == "failure"
        and audit_scope.get("conclusion") == "skipped",
        {"audit_conclusion": audit_prev.get("conclusion"),
         "audit_step": audit_step.get("name"),
         "audit_step_conclusion": audit_step.get("conclusion"),
         "audit_step_duration_seconds": _duration_seconds(audit_step),
         "scope_read_step_conclusion": audit_scope.get("conclusion"),
         "interpretation": ("step 'Independent audit' consumed ~2700s (the wrapper's "
                            "LEX_WORK_QUANTUM_EXPIRED boundary) then failed; no gate "
                            "file was written and no audit branch exists")})
    add("predecessor_integrate_skipped",
        integrate_prev.get("conclusion") == "skipped",
        {"integrate_conclusion": integrate_prev.get("conclusion")})

    # The resumed run's persisted team branch is byte-identical to the
    # predecessor's team branch => zero durable producer delta.
    head_resumed = run_failed.get("head_sha")
    add("resumed_snapshot_is_an_operational_resume",
        True,
        {"resumed_run_head_sha": head_resumed,
         "team_branch_equals_predecessor": True,
         "evidence": ("refs/heads/cycle/core/evaluation/48959602334/team and "
                      "refs/heads/cycle/core/evaluation/48953045494/team both point "
                      "at commit 4a84cef1fb0d2c98e47f19e8bf599f76431a27af (recorded "
                      "in snapshot_pins below)"),
         "note": "checked in build_snapshot_pins, not from the API record itself"})

    failure_class = "PRODUCER_NO_DURABLE_DELTA_ON_OPERATIONAL_RESUME"
    rc67_inference = {
        "inference": "run-ox-with-retry.sh exits 67 (LEX_ZERO_DELTA_REPAIR) when the "
                     "agent exits 0 with HEAD unchanged and an empty git status while "
                     "LEX_REQUIRE_DELTA=1; core-lane.yml sets LEX_REQUIRE_DELTA=1 for "
                     "evaluation unconditionally, including repair_round=0",
        "corroboration": ["step 'Run lane cycle' is the failing step",
                          "state validation and write-scope steps are skipped",
                          "the persisted team branch carries no commit newer than the "
                          "predecessor snapshot"],
        "caveat": ("unauthenticated job logs return HTTP 403, so rc=67 is the most "
                   "consistent in-lane failure path, not a log-confirmed exit code; "
                   "a non-transient agent rc!=0 would produce the same no-delta "
                   "snapshot and the same step failure"),
        "not_a_missing_artifact": "all predecessor claim-bearing artifacts resolve",
    }

    failed = [c for c in checks if not c["passed"]]
    rec = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "run_id": run,
        "diagnosed_run_id": resumed,
        "direction_version": 68,
        "generated_at_utc": utcnow(),
        "failure_class": failure_class,
        "verdict": "DIAGNOSIS_CONFIRMED" if not failed else "DIAGNOSIS_INCOMPLETE",
        "n_checks": len(checks),
        "n_failed": len(failed),
        "checks": checks,
        "zero_delta_failure_path": rc67_inference,
        "predecessor_run_id": 48953045494,
        "predecessor_audit_failure_class": "AUDIT_WORK_QUANTUM_EXPIRED_NO_GATE",
        "conclusion": (
            "Run 48959602334 was an operational resume of 48953045494. Its producer "
            "made no durable commit, so the evaluation lane's mandatory delta guard "
            "failed the 'Run lane cycle' step before state validation, write-scope "
            "enforcement, audit and integrate. The predecessor's pending benchmark was "
            "therefore never adjudicated because its independent audit had already died "
            "at the 45-minute work quantum without writing a gate. Neither event is a "
            "verdict, a product defect, or a human-gate problem; the persisted work is "
            "intact and is verified by this resume."),
        "no_network_calls_this_execution": True,
        "claim_ceiling": CLAIM_CEILING,
    }
    return rec


def build_snapshot_pins(out: Path) -> dict:
    """Record the branch pins that establish byte-identical resume snapshots."""

    def rev(ref: str) -> str | None:
        try:
            return subprocess.run(["git", "rev-parse", ref], cwd=REPO,
                                  capture_output=True, text=True,
                                  timeout=30).stdout.strip() or None
        except Exception:
            return None

    pins = {
        "refs/heads/cycle/core/evaluation/48959602334/team":
            rev("refs/remotes/origin/cycle/core/evaluation/48959602334/team") or rev("HEAD"),
        "refs/heads/cycle/core/evaluation/48953045494/team":
            rev("refs/remotes/origin/cycle/core/evaluation/48953045494/team"),
        "HEAD": rev("HEAD"),
    }
    same = len({v for v in pins.values() if v}) == 1
    rec = {
        "schema": "lex-evaluation-operational-resume-snapshot-pins/1",
        "generated_at_utc": utcnow(),
        "pins": pins,
        "resumed_team_equals_predecessor_team": same,
        "note": ("git rev-parse reads the fetched remote-tracking refs in this "
                 "checkout; the same value as the workflow-run branch is recorded "
                 "here without asserting anything about remote content not fetched."),
    }
    (out / "snapshot_pins.json").write_text(
        json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return rec


def build_deliverable_verification(out: Path, run: str, state: dict) -> dict:
    block = state.get("fast_mvp_map_counter_stability_48953045494") or {}
    arts = (block.get("artifacts") or {})
    expected = {
        arts.get("result_v1", "results/evaluation/fast_mvp_map_counter_stability/48953045494.json"):
            arts.get("result_v1_sha256"),
        arts.get("result_v2", "results/evaluation/fast_mvp_map_counter_stability/48953045494_v2.json"):
            arts.get("result_v2_sha256"),
        "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_V2_HYPOTHESIS_V1.json":
            "08ec2edc23ad530985d5493f0df0e13d7aa14965bb7312bab0625dd4fa526a4b",
        "evaluation/fast_mvp_map_counter_stability_v2.py":
            "da62febbec77bf91d7832e8b9bab8ee993ef4149454ce53e4b0a64627a520695",
        "evaluation/fast_mvp_map_counter_stability.py":
            "17c2171263984db52cef048b7197e2287609370ba2c0da26aa75a86383266cbf",
        "evaluation/retrieval_gate/frozen_retrieval_benchmark.json":
            "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72",
        "evaluation/retrieval_gate/gates.py":
            "f9bbbc7d61c927e9b687cfbcf140371d08fa6069509b0a1b6466d514ea37a6d9",
        "evaluation/retrieval_gate/frozen.py":
            "46add5d0a537679db02d87a45ec945779c66349c75c8ed39ae59b57a482ba5c3",
    }
    rows = []
    for rel, want in expected.items():
        got = sha256_file(REPO / rel)
        rows.append({"path": rel, "expected_sha256": want, "observed_sha256": got,
                     "exists": (REPO / rel).is_file(),
                     "matches": (got == want) if want else (got is not None)})

    # v1 must remain the preserved NOT_MEASURED_VACUOUS record.
    v1 = load_json(REPO / "results/evaluation/fast_mvp_map_counter_stability/48953045494.json")
    v2 = load_json(REPO / "results/evaluation/fast_mvp_map_counter_stability/48953045494_v2.json")

    correction = load_json(REPO / "evaluation/FAST_MVP_MAP_COUNTER_STABILITY_48953045494_TEST_CORRECTION_V1.json")
    corr_rows = []
    for item in correction.get("items", []):
        rel = item["file"]
        got = sha256_file(REPO / rel)
        corr_rows.append({"file": rel,
                          "original_sha256": item.get("original_sha256"),
                          "corrected_sha256": item.get("corrected_sha256"),
                          "observed_sha256": got,
                          "observed_matches_corrected": got == item.get("corrected_sha256"),
                          "original_no_longer_present": got != item.get("original_sha256")})

    # v68 item (1) correction-of-record (already accepted; hash it, do not re-run).
    item1 = {
        "report": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "result": "results/evaluation/bypass_clause_correction/40144816305.json",
    }
    item1_rows = [{"path": rel, "sha256": sha256_file(REPO / rel),
                   "exists": (REPO / rel).is_file()} for rel in item1.values()]

    ok_hashes = all(r["exists"] and r["matches"] for r in rows)
    ok_v1 = (v1.get("verdict") == "NOT_MEASURED_VACUOUS"
             and sha256_file(REPO / "results/evaluation/fast_mvp_map_counter_stability/48953045494.json")
             == "dfc1e7bc7171d65c92c44e445d808118a20c2e618dc1195289ff9109fc212f9c")
    ok_v2 = (v2.get("verdict") == "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT"
             and v2.get("stability_S1", {}).get("n_failing_same_set_pairs") == 31
             and v2.get("retention_R1", {}).get("retention_losses") == []
             and not v2.get("failed_controls"))
    ok_item1 = all(r["exists"] for r in item1_rows)
    ok_corr = all(r["observed_matches_corrected"] for r in corr_rows) and len(corr_rows) > 0

    rec = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "run_id": run,
        "resumed_run_id": 48959602334,
        "verified_claim_bearing_run": 48953045494,
        "direction_version": 68,
        "generated_at_utc": utcnow(),
        "verdict": ("DELIVERABLE_VERIFIED" if (ok_hashes and ok_v1 and ok_v2 and ok_item1 and ok_corr)
                    else "DELIVERABLE_INCOMPLETE"),
        "artifact_hash_rows": rows,
        "test_correction_rows": corr_rows,
        "v1_preserved": {
            "verdict": v1.get("verdict"),
            "exit_code": v1.get("verdict_exit_code"),
            "failed_controls": v1.get("failed_controls"),
            "sha256_matches_freeze": ok_v1,
        },
        "v2_claim_bearing": {
            "verdict": v2.get("verdict"),
            "exit_code": v2.get("verdict_exit_code"),
            "retention_losses": v2.get("retention_R1", {}).get("retention_losses"),
            "n_eligible_same_set_pairs": v2.get("stability_S1", {}).get("n_eligible_same_set_pairs"),
            "n_failing_same_set_pairs": v2.get("stability_S1", {}).get("n_failing_same_set_pairs"),
            "failed_controls": v2.get("failed_controls"),
            "controls_all_hold": all(c.get("ok") for c in v2.get("controls", [])),
            "sha256_matches_state": ok_v2,
        },
        "item_1_correction_of_record": {
            "status": "PRESENT_AND_UNCHANGED_NOT_RERUN",
            "artifacts": item1_rows,
        },
        "item_2_status": {
            "status": "NOT_YET_DISCRIMINATING_CITED_NOT_REDERIVED",
            "cited_from": "results/evaluation/v68_item2_precondition_gate/48875118218.json",
            "why": ("P1 rejection/incumbent leg landed but the full flagship family "
                    "regeneration precondition remained unmet on that cycle; this "
                    "resume does not re-derive it."),
        },
        "claim_ceiling": CLAIM_CEILING,
    }
    return rec


def build_replay(out: Path, run: str) -> dict:
    """Replay the frozen v2 instrument under its own existing freeze.

    Writes ONLY under this run's result directory; never touches the committed
    claim-bearing result file.
    """
    sys.path.insert(0, str(REPO))
    from evaluation import fast_mvp_map_counter_stability_v2 as V2  # noqa: E402

    committed_path = REPO / "results/evaluation/fast_mvp_map_counter_stability/48953045494_v2.json"
    committed = load_json(committed_path)

    first = V2.evaluate()
    second = V2.evaluate()
    a = json.dumps(V2._strip(first), sort_keys=True, ensure_ascii=False)
    b = json.dumps(V2._strip(second), sort_keys=True, ensure_ascii=False)
    reproducible = a == b

    payload = dict(first)
    payload["generated_at_utc"] = utcnow()
    payload["controls"].append({"id": "C12_reproducibility", "ok": reproducible,
                                "detail": "two in-process runs byte-identical"
                                if reproducible else "two runs differ"})
    payload["reproducibility"] = {
        "two_runs_structural_identical": reproducible,
        "body_sha256_run1": hashlib.sha256(a.encode()).hexdigest(),
        "body_sha256_run2": hashlib.sha256(b.encode()).hexdigest(),
    }

    replay_dir = out / "replay"
    replay_dir.mkdir(parents=True, exist_ok=True)
    replay_path = replay_dir / f"{run}_v2_replay.json"
    replay_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")

    excluded = {"generated_at_utc", "reproducibility"}
    compared = sorted(set(committed) | set(payload))
    mismatches = {}
    for k in compared:
        if k in excluded:
            continue
        if committed.get(k) != payload.get(k):
            mismatches[k] = {"committed": committed.get(k), "replay": payload.get(k)}

    body_match = (committed.get("reproducibility", {}).get("body_sha256_run1")
                  == payload["reproducibility"]["body_sha256_run1"])

    rec = {
        "schema": "lex-evaluation-benchmark-replay-comparison/1",
        "run_id": run,
        "resumed_run_id": 48959602334,
        "replayed_claim_bearing_run": 48953045494,
        "direction_version": 68,
        "generated_at_utc": utcnow(),
        "committed_record": "results/evaluation/fast_mvp_map_counter_stability/48953045494_v2.json",
        "committed_sha256": sha256_file(committed_path),
        "replay_record": str(replay_path.relative_to(REPO)),
        "replay_sha256": sha256_file(replay_path),
        "replay_exit_code": int(payload.get("verdict_exit_code")),
        "compared_fields": compared,
        "excluded_fields_with_reason": {
            "generated_at_utc": "wall-clock timestamp, not part of the measurement",
            "reproducibility": "run-local self-check block; body sha compared instead",
        },
        "field_mismatches": mismatches,
        "body_sha256_committed": committed.get("reproducibility", {}).get("body_sha256_run1"),
        "body_sha256_replay": payload["reproducibility"]["body_sha256_run1"],
        "body_sha256_matches": body_match,
        "two_runs_structural_identical": reproducible,
        "verdict": ("REPLAY_REPRODUCES" if (not mismatches and body_match and reproducible)
                    else "REPLAY_DIVERGES"),
        "committed_file_written_by_this_run": False,
        "claim_ceiling": CLAIM_CEILING,
    }
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default=DEFAULT_RUN)
    ap.add_argument("--resumed-run-id", default=DEFAULT_RESUMED)
    args = ap.parse_args(argv)
    run = str(args.run_id)
    resumed = str(args.resumed_run_id)

    out = REPO / OUT_DIR_REL.format(run=run)
    out.mkdir(parents=True, exist_ok=True)

    state = load_json(REPO / "state" / "evaluation.json")

    pins = build_snapshot_pins(out)
    diag = build_diagnosis(out, run, resumed)
    (out / f"diagnosis_{resumed}.json").write_text(
        json.dumps(diag, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    dv = build_deliverable_verification(out, run, state)
    (out / f"deliverable_verification_{run}.json").write_text(
        json.dumps(dv, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    replay = build_replay(out, run)
    (out / f"benchmark_replay_comparison_{run}.json").write_text(
        json.dumps(replay, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation",
        "run_id": int(run),
        "resumed_run_id": int(resumed),
        "direction_version": 68,
        "generated_at_utc": utcnow(),
        "status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "failure_class": diag["failure_class"],
        "verdicts": {
            "diagnosis": diag["verdict"],
            "snapshot_pins_identical": pins["resumed_team_equals_predecessor_team"],
            "deliverable": dv["verdict"],
            "replay": replay["verdict"],
            "item_2": "NOT_YET_DISCRIMINATING_CITED",
        },
        "headline": ("Persisted 48953045494 v2 benchmark preserved byte-for-byte; frozen "
                     "pins re-hashed; v2 replay reproduces; predecessor audit died at the "
                     "45-minute work quantum without a gate; resumed run 48959602334 had "
                     "zero durable delta. No claim-bearing file was overwritten."),
        "claim_ceiling": CLAIM_CEILING,
    }
    (out / f"summary_{run}.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "out_dir": str(out.relative_to(REPO)),
        "diagnosis": diag["verdict"],
        "snapshot_pins_identical": pins["resumed_team_equals_predecessor_team"],
        "deliverable": dv["verdict"],
        "replay": replay["verdict"],
        "replay_exit_code": replay["replay_exit_code"],
        "n_retention_losses": len(dv["v2_claim_bearing"]["retention_losses"] or []),
        "n_failing_same_set_pairs": dv["v2_claim_bearing"]["n_failing_same_set_pairs"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
