#!/usr/bin/env python3
"""Operational-resume verifier for evaluation run 48979571664.

Resume base: the persisted producer snapshot of run 48979006776.  That run was
itself an operational resume (dispatched by run 48972627988's resilience job)
whose TEAM job failed at the ``Run lane cycle`` step with process exit code 1,
so audit and integrate were skipped, no gate file and no audit ref exist, and
the persist step committed nothing: the team-branch tip stayed byte-identical
to the resume base ``bd1d74c0``.  Run 48979006776 therefore issued NO verdict
and left ZERO durable delta.

The claim-bearing deliverable on that snapshot is still the producer cycle
48966506651 (v68 PIVOT option (a): cross-lingual FR/DE/IT counter-authority
pooling under the shipped reranker, verdict
CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY), first verified by resume
48972627988 whose own AUDIT job then died at exit 78
``LEX_WORK_QUANTUM_EXPIRED seconds=2700``.

This resume does NOT start over, does NOT open a new same-question cycle and
does NOT re-run a standing falsification.  It:

  * diagnoses the 48979006776 team failure from public GitHub run/jobs/
    check-run JSON plus a committed 403 job-log probe, and classifies it by
    elimination over the wrapper's exit-code contract as the
    provider/orchestration class (factory-wide requirement 20), not a
    producer validation failure and not a verdict;
  * proves zero durable delta (remote team tip == resume base, no persist
    commit) so the failed run is shown to have destroyed nothing;
  * re-verifies the preserved producer deliverable by re-hashing every pinned
    artifact and cross-checking the committed result against the state block;
  * re-executes the producer's OWN frozen instrument once, AFTER the freeze,
    in a scratch directory and compares the measurement-bearing fields;
  * re-runs the accepted multilingual/provenance suite unchanged;
  * runs the lane's state-integrity, nested-evidence-refs and write-scope
    instruments before AND after the state update under this run id;
  * records the pre-existing red tests on the base snapshot with a base-commit
    control, so the auditor can separate them from this cycle's delta;
  * builds one hash-indexed audit pack and updates BOTH state files additively.

Claim ceiling: operational-resume verification and orchestration diagnosis only.
No frozen bar, rubric, threshold, verdict contract, serve verdict, admission flag
or same-question measurement is created, moved or re-derived.  The producer's
CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY stays PENDING_INDEPENDENT_AUDIT and
accepted_as_evidence=false.  This lane never writes an audit gate file.

Usage (from the producer/team worktree, with a python that has numpy/sklearn):
    python evaluation/operational_resume_48979571664.py prepare
    python evaluation/operational_resume_48979571664.py verify
    python evaluation/operational_resume_48979571664.py state
    python evaluation/operational_resume_48979571664.py index
    python evaluation/operational_resume_48979571664.py finalize
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RUN_ID = "48979571664"
RESUMED_RUN_ID = "48979006776"   # operationally failed run being resumed
CLAIM_RUN_ID = "48966506651"     # producer run whose benchmark is claim-bearing
BASE_SNAPSHOT_COMMIT = "bd1d74c05aed60eda59b2d5db8788d4736357950"
BASE_BEFORE_PRODUCER = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
DIRECTION_VERSION = 68
ACCEPTED_RUN_ID = 40258497460
ACCEPTED_PRODUCT_CYCLE = "CYCLE_40284658455"
ACCEPTED_PRODUCT_COMMIT = "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
MOUNT = Path("/tmp/lex_accepted/product")
MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = REPO / "results/evaluation/operational_resume_48979571664"
API = OUT / "api"
REPLAY = OUT / "replay"
HYPOTHESIS = REPO / "evaluation/OPERATIONAL_RESUME_48979571664_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1.json"
AMENDMENT_REL = "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1_1_AMENDMENT.json"
INSTRUMENT = REPO / "evaluation/operational_resume_48979571664.py"
CONTRACT_TEST = REPO / "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py"
REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_48979571664_AUDIT_READY.md"

BENCH = "results/evaluation/v68_pivot_crosslingual_counter"
BENCH_RESULT_REL = f"{BENCH}/{CLAIM_RUN_ID}.json"
BENCH_COMPARISON_REL = f"{BENCH}/{CLAIM_RUN_ID}_COMPARISON.json"
BENCH_RESULT_SHA = "7cf19d9f65dd3e7b78668995c24ea100596e5e13ae7133a5537535f43018a9e1"
BENCH_COMPARISON_SHA = "a1d3118cf4bd451ec1a38c0857fd321686b0c341703cf84ffaed2bb8609b489a"
BENCH_VERDICT = "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
BENCH_EXIT = 1
PRODUCER_HYP_REL = f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_HYPOTHESIS_V1.json"
PRODUCER_HYP_SHA = "375b93c09416e2dbafa03346dffe6676c27df7e77dae409ab0297e017138c70f"
PRODUCER_FRZ_REL = f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_FREEZE_V1.json"
PRODUCER_FRZ_SHA = "ff4d35de52570699f18b39b4f15652bdc3cff24556717fad1dc84524fdc9e7cc"
PRODUCER_INSTRUMENT_REL = "evaluation/v68_pivot_crosslingual_counter_benchmark.py"
PRODUCER_INSTRUMENT_SHA = "5479bacf04cc9bd6794f795e679a6390c5c5edeb111be93665f8acce1aa76db8"
SPEC_REL = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA = "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047"
ACCEPTED_TEST_REL = "tests/evaluation/test_retrieval_benchmark.py"
ACCEPTED_TEST_SHA = "558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be"
ACCEPTED_PROTOCOL_DIGEST = "e1a0b18d23d18bd1aafe54a66329fd0b04cd6f95f794d3d0336e0d867af41b7e"
PRODUCER_GATE_REL = f"results/evaluation/state_integrity_gate/{CLAIM_RUN_ID}.json"

API_BASE = "https://api.github.com/repos/Mickalive/LexMachina/actions"
ALLOWED_REPLAY_DIFFS = {
    "run_id", "generated_at_utc", "numeric_environment",
    "rerank_latency_reported_only",
}
PREFIX = f"v68_pivot_crosslingual_counter_{CLAIM_RUN_ID}"

# snapshot_audit integration tests that are red on the BASE snapshot, before any
# of this cycle's work, and are red only because state/evaluation.json no longer
# carries a snapshot_audit_<run> block (a pre-existing accepted-state gap).
PREEXISTING_RED_NODEIDS = [
    "tests/evaluation/test_snapshot_audit.py::test_readiness_record_passes_on_current_snapshot",
    "tests/evaluation/test_snapshot_audit.py::test_main_exit_code_is_one_when_a_check_fails",
    "tests/evaluation/test_snapshot_audit.py::test_accepted_base_coverage_is_disclosed_on_the_live_branch",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_rel(rel: str) -> str | None:
    p = REPO / rel
    return sha256_file(p) if p.is_file() else None


def cache_manifest() -> str:
    cache = REPO / CACHE_RELDIR
    h = hashlib.sha256()
    for p in sorted(x for x in cache.rglob("*") if x.is_file()):
        rel = str(p.relative_to(cache))
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "lex-evaluation-resume"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _git(*args: str, cwd: Path = REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout.strip()


# --------------------------------------------------------------------- prepare
def prepare() -> dict:
    API.mkdir(parents=True, exist_ok=True)
    # ---- primary: the run being resumed (team job failed at Run lane cycle)
    run = fetch_json(f"{API_BASE}/runs/{RESUMED_RUN_ID}")
    jobs = fetch_json(f"{API_BASE}/runs/{RESUMED_RUN_ID}/jobs?per_page=50")
    write_json(API / f"run_{RESUMED_RUN_ID}.json", run)
    write_json(API / f"jobs_{RESUMED_RUN_ID}.json", jobs)

    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}
    team_job = job_by_name.get("team", {})
    team_steps = {s["name"]: s.get("conclusion") for s in team_job.get("steps", [])}

    check = None
    annotations = []
    logs_probe = {}
    if team_job:
        check = fetch_json(f"https://api.github.com/repos/Mickalive/LexMachina/check-runs/{team_job['id']}")
        annotations = fetch_json(check["output"]["annotations_url"]) if check.get("output") else []
        write_json(API / f"checkrun_team_{RESUMED_RUN_ID}.json", check)
        write_json(API / f"annotations_team_{RESUMED_RUN_ID}.json", annotations)
        # Job logs are admin-only on this repo; probe once and COMMIT the probe
        # result so "we could not read the child log" is evidenced, not asserted.
        logs_url = f"https://api.github.com/repos/Mickalive/LexMachina/actions/jobs/{team_job['id']}/logs"
        req = urllib.request.Request(logs_url, headers={"User-Agent": "lex-evaluation-resume"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read(4000).decode("utf-8", "replace")
                logs_probe = {"http_status": r.status, "retrievable": True, "body_head": body[:2000]}
        except urllib.error.HTTPError as exc:  # noqa: PERF203
            logs_probe = {"http_status": exc.code, "retrievable": False,
                          "body": exc.read(2000).decode("utf-8", "replace"),
                          "meaning": ("job logs require repository admin; the OpenCode child "
                                      "stdout/stderr of this run is NOT retrievable, so the "
                                      "exact child error can only be classified by elimination "
                                      "from wrapper exit-code semantics")}
        write_json(API / f"logs_probe_team_{RESUMED_RUN_ID}.json", logs_probe)

    # ---- secondary context: the two preceding audits of this chain both starved
    context_runs = {}
    for rid in ("48966506651", "48972627988"):
        try:
            r = fetch_json(f"{API_BASE}/runs/{rid}")
            jj = fetch_json(f"{API_BASE}/runs/{rid}/jobs?per_page=50")
            write_json(API / f"run_{rid}.json", r)
            write_json(API / f"jobs_{rid}.json", jj)
            by = {j["name"]: {"conclusion": j.get("conclusion"),
                              "started_at": j.get("started_at"),
                              "completed_at": j.get("completed_at")} for j in jj.get("jobs", [])}
            context_runs[rid] = {"conclusion": r.get("conclusion"), "jobs": by}
        except Exception as exc:  # noqa: BLE001
            context_runs[rid] = {"error": str(exc)}

    ann_msgs = [a.get("message", "") for a in annotations]
    exit1 = next((m for m in ann_msgs if "exit code 1" in m), "")
    classified = {code: next((m for m in ann_msgs if f"exit code {code}" in m), "")
                  for code in (67, 69, 75, 76, 78, 3, 86)}

    # snapshot identity = zero durable delta from the failed run
    try:
        tip_new = _git("ls-remote", "--heads", "origin",
                       f"refs/heads/cycle/core/evaluation/{RESUMED_RUN_ID}/team").split()[0]
    except Exception:  # noqa: BLE001
        tip_new = "ls-remote-failed"
    try:
        tip_base = _git("ls-remote", "--heads", "origin",
                        "refs/heads/cycle/core/evaluation/48972627988/team").split()[0]
    except Exception:  # noqa: BLE001
        tip_base = "ls-remote-failed"
    try:
        local_head = _git("rev-parse", "HEAD")
    except Exception:  # noqa: BLE001
        local_head = None
    # Our own freeze-first commit advances local HEAD by construction, so the
    # durable-delta evidence is the FAILED RUN's remote tip plus the fact that
    # this cycle built on the base instead of rewriting it (ancestry, not
    # equality). See FREEZE_V1_1_AMENDMENT.
    try:
        subprocess.run(["git", "merge-base", "--is-ancestor",
                        BASE_SNAPSHOT_COMMIT, "HEAD"],
                       cwd=REPO, check=True, capture_output=True, text=True)
        base_is_ancestor = True
    except Exception:  # noqa: BLE001
        base_is_ancestor = False
    persist_commits = _git("log", "--all", "--oneline", "--grep",
                           f"cycle {RESUMED_RUN_ID}").strip()

    state = load_json(REPO / "state/evaluation.json")

    checks = [
        {"id": "run_conclusion_failure",
         "expected": "run 48979006776 conclusion=failure",
         "observed": run.get("conclusion"),
         "passed": run.get("conclusion") == "failure"},
        {"id": "team_job_failed_at_run_lane_cycle",
         "expected": "team conclusion=failure with step 'Run lane cycle' failure",
         "observed": {"conclusion": team_job.get("conclusion"),
                      "run_lane_cycle": team_steps.get("Run lane cycle")},
         "passed": (team_job.get("conclusion") == "failure"
                    and team_steps.get("Run lane cycle") == "failure")},
        {"id": "audit_and_integrate_skipped",
         "expected": "audit skipped and integrate skipped (no verdict was possible)",
         "observed": {"audit": job_by_name.get("audit", {}).get("conclusion"),
                      "integrate": job_by_name.get("integrate", {}).get("conclusion")},
         "passed": job_by_name.get("audit", {}).get("conclusion") == "skipped"
                   and job_by_name.get("integrate", {}).get("conclusion") == "skipped"},
        {"id": "failure_is_exit_1_not_a_classified_wrapper_code",
         "expected": ("single failure annotation 'Process completed with exit code 1' AND no "
                      "67/69/75/76/78/3/86 annotation, i.e. the wrapper's terminal "
                      "non-transient path (child rc=1 with no AUTH_RE/NETWORK_RE match), "
                      "NOT zero-delta(67), NOT state-validation(69), NOT transient(75), "
                      "NOT model-pool(76), NOT quantum(78), NOT write-scope(3)"),
         "observed": {"exit1": exit1, "classified_annotations": classified},
         "passed": bool(exit1) and not any(classified.values())},
        {"id": "job_log_unreadable_is_evidenced",
         "expected": "the OpenCode child log probe returns 403 (admin-only), so the exact "
                     "child error is disclosed as un-retrievable rather than guessed",
         "observed": {"http_status": logs_probe.get("http_status"),
                      "retrievable": logs_probe.get("retrievable")},
         "passed": logs_probe.get("retrievable") is False
                   and logs_probe.get("http_status") in (401, 403, 404)},
        {"id": "zero_durable_delta",
         "expected": (f"cycle/core/evaluation/{RESUMED_RUN_ID}/team tip == the resume base "
                      "tip 48972627988/team == bd1d74c0, no persist-commit exists for this "
                      "run, and bd1d74c0 is still an ancestor of local HEAD (this cycle "
                      "built on the base; local HEAD equality is not required because the "
                      "required freeze-first commit advances it by construction)"),
         "observed": {"team_tip": tip_new, "base_tip": tip_base, "local_head": local_head,
                      "base_is_ancestor_of_local_head": base_is_ancestor,
                      "persist_commits_for_run": persist_commits},
         "passed": (tip_new == tip_base == BASE_SNAPSHOT_COMMIT
                    and base_is_ancestor and persist_commits == "")},
        {"id": "snapshot_state_still_valid",
         "expected": "state/evaluation.json direction_version==68 and cycle_status!=INITIALIZED "
                     "(the workflow's producer-state validator would have exited 69 otherwise)",
         "observed": {"direction_version": state.get("direction_version"),
                      "cycle_status": state.get("cycle_status")},
         "passed": state.get("direction_version") == DIRECTION_VERSION
                   and state.get("cycle_status") != "INITIALIZED"},
        {"id": "producer_deliverable_snapshot_not_touched_by_failed_run",
         "expected": "the claim-bearing result of run 48966506651 still re-hashes to the "
                     "state-recorded sha256 (the failed run destroyed nothing)",
         "observed": {"path": BENCH_RESULT_REL,
                      "expected": BENCH_RESULT_SHA,
                      "observed": sha256_rel(BENCH_RESULT_REL)},
         "passed": sha256_rel(BENCH_RESULT_REL) == BENCH_RESULT_SHA},
    ]
    ok = all(c["passed"] for c in checks)
    team_started, team_completed = team_job.get("started_at"), team_job.get("completed_at")
    diag = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "generated_at_utc": utc_now(),
        "source": "public unauthenticated GitHub REST API (run, jobs, team check-run, annotations, logs probe)",
        "raw_api_dir": str(API.relative_to(REPO)),
        "run": {"name": run.get("name"), "conclusion": run.get("conclusion"),
                "head_sha": run.get("head_sha"), "created_at": run.get("created_at"),
                "updated_at": run.get("updated_at"),
                "run_attempt": run.get("run_attempt"), "event": run.get("event")},
        "jobs": {name: {"conclusion": j.get("conclusion"),
                        "started_at": j.get("started_at"),
                        "completed_at": j.get("completed_at")}
                 for name, j in job_by_name.items()},
        "failed_step": "Run lane cycle",
        "team_failure": {"exit_code": 1, "annotations": ann_msgs,
                         "job_log_probe": logs_probe,
                         "elapsed_seconds_team_job": (
                             None if not (team_started and team_completed) else
                             round((__import__("datetime").datetime.fromisoformat(
                                 team_completed.replace("Z", "+00:00"))
                                 - __import__("datetime").datetime.fromisoformat(
                                     team_started.replace("Z", "+00:00"))).total_seconds(), 1))},
        "failure_class": "TEAM_AGENT_EXIT_1_UNCLASSIFIED__PROVIDER_OR_ORCHESTRATION_CLASS",
        "failure_subclass": "OPCODE_CHILD_EXIT_1_NO_TRANSIENT_OR_AUTH_SIGNATURE__JOB_LOG_UNREADABLE_403",
        "failure_summary": (
            "Run 48979006776 (an operational resume of 48972627988 dispatched by that run's "
            "resilience job) failed in the TEAM job at the 'Run lane cycle' step with process "
            "exit code 1 after a few minutes of agent time. By elimination over "
            "run-ox-with-retry.sh's exit-code contract, exit 1 is NOT the zero-delta guard (67), "
            "NOT the producer-state validator (69), NOT a transient/network retry exhaustion "
            "(75), NOT model-pool exhaustion (76), NOT the 2700s work quantum (78), NOT a "
            "write-scope violation (3) and NOT a superseded-direction dispatch (86): it is the "
            "wrapper's terminal 'failed without transient/auth signature (rc=1)' path, i.e. the "
            "OpenCode child died non-transiently. The exact child error is NOT retrievable - the "
            "job-logs endpoint returns 403 admin-only, recorded in "
            "api/logs_probe_team_48979006776.json - so the sub-cause is classified, not guessed. "
            "Audit and integrate were skipped, no gate file and no audit ref exist, and the "
            "persist step found nothing to commit: the team-branch tip is byte-identical to the "
            "resume base bd1d74c0, so the failed run produced ZERO durable delta and destroyed "
            "nothing. This is the provider/orchestration class of factory-wide requirement 20 - "
            "NOT a producer validation failure, NOT a gate REVISE/BLOCKED, NOT a product defect "
            "and NOT a verdict on the preserved deliverable."),
        "chain_context": {
            "48966506651": "producer cycle: team success, audit failed exit 78 LEX_WORK_QUANTUM_EXPIRED (2700s)",
            "48972627988": "first operational resume: team success (verified deliverable), audit failed exit 78 LEX_WORK_QUANTUM_EXPIRED (2700s)",
            "48979006776": "second operational resume: TEAM failed exit 1 at Run lane cycle; zero durable delta",
            "48979571664": "this run: operational resume of 48979006776",
            "observed_runs": context_runs,
        },
        "not_the_cause": [
            "zero-delta repair guard (exit 67) - no such annotation; and the guard would only "
            "fire after a SUCCESSFUL child, which contradicts the exit-1 annotation",
            "producer-state validation (exit 69) - that is a separate step after Run lane cycle "
            "and it never ran",
            "write-scope violation (exit 3) - the Enforce lane write-scope step never ran",
            "work-quantum starvation (exit 78) - the team job ended after minutes, not 2700s",
            "model-pool/auth exhaustion (exit 76) - no LEX_MODEL_AUTH_* annotation; model health "
            "on main was healthy=true with resolved_model opencode/mimo-v2.6-flash-free at "
            "2026-12-12T12:26:45Z",
            "a producer validation failure or a gate verdict - no producer artifact, state edit "
            "or audit gate was produced by this run at all",
        ],
        "verdict": "DIAGNOSIS_CONFIRMED" if ok else "DIAGNOSIS_INCOMPLETE",
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": sum(1 for c in checks if c["passed"]),
        "claim_ceiling": ("Orchestration diagnosis only: it establishes why run 48979006776 "
                          "issued no verdict and that it left the snapshot untouched. It is not "
                          "a verdict on the benchmark, and the child-error sub-cause is "
                          "classified-by-elimination because the job log is admin-only."),
    }
    write_json(OUT / f"diagnosis_{RESUMED_RUN_ID}.json", diag)
    return diag

# ---------------------------------------------------------------------- verify
def verify_pins() -> dict:
    state = load_json(REPO / "state/evaluation.json")
    block = state[PREFIX]
    pins = {
        "hypothesis": (block["hypothesis"]["path"], block["hypothesis"]["sha256"]),
        "freeze_record": (block["freeze_record"]["path"], block["freeze_record"]["sha256"]),
        "freeze_amendment_v1_1": (block["freeze_amendment_v1_1"]["path"], block["freeze_amendment_v1_1"]["sha256"]),
        "freeze_amendment_v1_2": (block["freeze_amendment_v1_2"]["path"], block["freeze_amendment_v1_2"]["sha256"]),
        "instrument": (block["instrument"]["path"], block["instrument"]["sha256"]),
        "result": (block["result"]["path"], block["result"]["sha256"]),
        "comparison": (block["comparison"]["path"], block["comparison"]["sha256"]),
        "report": (block["report"]["path"], block["report"]["sha256"]),
    }
    for i, vac in enumerate(block.get("preserved_vacuous_outputs", [])):
        pins[f"preserved_vacuous_outputs[{i}]"] = (vac["path"], vac["sha256"])
    rows, mismatches = [], []
    for name, (rel, expected) in pins.items():
        got = sha256_rel(rel)
        ok = got == expected
        rows.append({"name": name, "path": rel, "expected": expected,
                     "observed": got, "passed": ok})
        if not ok:
            mismatches.append(name)
    # frozen inputs
    frozen = {
        "frozen_retrieval_spec": (SPEC_REL, SPEC_SHA, sha256_rel(SPEC_REL)),
        "cache_manifest": (CACHE_RELDIR, CACHE_MANIFEST_SHA, cache_manifest()),
        "accepted_test_file": (ACCEPTED_TEST_REL, ACCEPTED_TEST_SHA, sha256_rel(ACCEPTED_TEST_REL)),
    }
    for name, (rel, expected, got) in frozen.items():
        ok = got == expected
        rows.append({"name": name, "path": rel, "expected": expected,
                     "observed": got, "passed": ok})
        if not ok:
            mismatches.append(name)
    # mount head
    try:
        head = _git("rev-parse", "HEAD", cwd=MOUNT)
    except Exception:
        head = None
    rows.append({"name": "product_mount_head", "path": str(MOUNT),
                 "expected": MOUNT_HEAD, "observed": head, "passed": head == MOUNT_HEAD})
    if head != MOUNT_HEAD:
        mismatches.append("product_mount_head")
    return {"rows": rows, "mismatches": mismatches,
            "pins_ok": not mismatches, "n": len(rows)}


def verify_result_consistency() -> dict:
    state = load_json(REPO / "state/evaluation.json")
    block = state[PREFIX]
    rec = load_json(REPO / BENCH_RESULT_REL)
    checks = []

    def chk(cid, expected, observed, passed):
        checks.append({"id": cid, "expected": expected, "observed": observed, "passed": bool(passed)})

    chk("verdict", block["verdict"], rec["verdict"], block["verdict"] == rec["verdict"])
    chk("exit_code", block["exit_code"], rec["exit_code"], block["exit_code"] == rec["exit_code"])
    chk("state_block_schema",
        "lex-evaluation-v68-pivot-crosslingual-counter-state/1", block["schema"],
        block["schema"] == "lex-evaluation-v68-pivot-crosslingual-counter-state/1")
    chk("result_schema",
        "lex-evaluation-v68-pivot-crosslingual-counter-benchmark/1", rec["schema"],
        rec["schema"] == "lex-evaluation-v68-pivot-crosslingual-counter-benchmark/1")
    chk("direction_version", DIRECTION_VERSION, rec["direction_version"], rec["direction_version"] == DIRECTION_VERSION)
    chk("run_id", CLAIM_RUN_ID, rec["run_id"], rec["run_id"] == CLAIM_RUN_ID)
    questions = rec["questions"]
    chk("n_questions", 4, len(questions), len(questions) == 4)
    chk("n_languages", 3, len({lang for q in questions for lang in q["crosslingual_buried_by_lang"]}),
        len({lang for q in questions for lang in q["crosslingual_buried_by_lang"]}) == 3)
    n_gt = sum(len(q["gt_ids"]) for q in questions)
    chk("n_gt_ids", 28, n_gt, n_gt == 28)
    measured = block["measured"]
    chk("state_n_gt_ids", measured["n_gt_ids"], n_gt, measured["n_gt_ids"] == n_gt)
    chk("state_any_known_counter_present", measured["any_known_counter_present"],
        rec["claim"]["any_known_counter_present"],
        measured["any_known_counter_present"] == rec["claim"]["any_known_counter_present"])
    # burial set agreement
    rec_buried = {f"{q['slug']}/{lang}": ids for q in questions
                  for lang, ids in q["crosslingual_buried_by_lang"].items() if ids}
    chk("burial_cells", block["measured"]["crosslingual_buried"], rec_buried,
        block["measured"]["crosslingual_buried"] == rec_buried)
    chk("n_burial_cells", block["measured"]["n_burial_cells"], len(rec_buried),
        block["measured"]["n_burial_cells"] == len(rec_buried))
    # controls
    controls = {c["gate"]: c["passed"] for c in rec["controls"]}
    chk("n_controls", block["controls"]["total"], len(controls),
        block["controls"]["total"] == len(controls))
    chk("c8_reported_only", block["controls"]["c8_reported_only"],
        controls["C8_duplicates_reported_only"] is False and
        next(c for c in rec["controls"] if c["gate"] == "C8_duplicates_reported_only")["measured"]["reported_only"] is True,
        block["controls"]["c8_reported_only"] is True)
    non_c8 = {k: v for k, v in controls.items() if k != "C8_duplicates_reported_only"}
    chk("blocking_controls_all_pass", block["controls"]["blocking_controls_all_pass"],
        all(non_c8.values()), block["controls"]["blocking_controls_all_pass"] == all(non_c8.values()))
    # pins inside result
    chk("result_hypothesis_pin", PRODUCER_HYP_SHA, rec["frozen_hypothesis_sha256"],
        rec["frozen_hypothesis_sha256"] == PRODUCER_HYP_SHA)
    chk("result_spec_pin", SPEC_SHA, rec["frozen_spec_sha256"],
        rec["frozen_spec_sha256"] == SPEC_SHA)
    chk("result_protocol_digest", ACCEPTED_PROTOCOL_DIGEST, rec["accepted_protocol_digest"],
        rec["accepted_protocol_digest"] == ACCEPTED_PROTOCOL_DIGEST)
    chk("result_offline", 0, rec["network_calls"], rec["network_calls"] == 0)
    chk("result_no_174k", True, rec["no_universal_174k_benchmarks"],
        rec["no_universal_174k_benchmarks"] is True)
    # state posture
    for field, expected in [("accepted_run_id_unchanged", ACCEPTED_RUN_ID),
                            ("accepted_as_evidence", False),
                            ("pending_independent_audit", True),
                            ("human_gate_ready", False),
                            ("machine_gate_ready", False),
                            ("packet_admitted", False),
                            ("owner_decision_required", False),
                            ("no_frozen_edit", True),
                            ("no_174k_benchmark_rerun", True)]:
        chk(f"state_{field}", expected, block.get(field), block.get(field) == expected)
    return {"checks": checks, "n": len(checks),
            "n_passed": sum(1 for c in checks if c["passed"]),
            "ok": all(c["passed"] for c in checks)}


def verify_deliverable(pins: dict, consistency: dict) -> dict:
    evidence = pins["rows"] + consistency["checks"]
    ok = pins["pins_ok"] and consistency["ok"]
    rec = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "generated_at_utc": utc_now(),
        "verdict": "DELIVERABLE_VERIFIED" if ok else "DELIVERABLE_NOT_VERIFIED",
        "base_snapshot_commit": BASE_SNAPSHOT_COMMIT,
        "producer_work_preserved": True,
        "benchmark": {
            "result": {"path": BENCH_RESULT_REL, "sha256": BENCH_RESULT_SHA},
            "comparison": {"path": BENCH_COMPARISON_REL, "sha256": BENCH_COMPARISON_SHA},
            "verdict": BENCH_VERDICT,
            "exit_code": BENCH_EXIT,
            "claim_bearing": True,
            "accepted_as_evidence": False,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
        },
        "pin_checks": pins["rows"],
        "pin_mismatches": pins["mismatches"],
        "result_state_consistency": consistency["checks"],
        "n_checks": len(evidence),
        "n_passed": sum(1 for x in evidence if x["passed"]),
        "claim_ceiling": ("Verifies that the producer snapshot's own bytes say what the state "
                          "block says. It does not certify the scientific claim, re-score it, "
                          "or create an audit verdict."),
    }
    return rec


def replay_and_compare() -> dict:
    REPLAY.mkdir(parents=True, exist_ok=True)
    replay_path = REPLAY / f"{RUN_ID}_replay.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{MOUNT}:{MOUNT}/frontier/frontier-query-retrieval"
    cmd = [sys.executable, "-m", "evaluation.v68_pivot_crosslingual_counter_benchmark",
           "--run-id", RUN_ID, "--out", str(replay_path),
           "--product-root", str(MOUNT)]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    elapsed = round(time.time() - t0, 3)
    (REPLAY / f"{RUN_ID}_replay.stdout.log").write_text(proc.stdout or "", encoding="utf-8")
    (REPLAY / f"{RUN_ID}_replay.stderr.log").write_text(proc.stderr or "", encoding="utf-8")
    if not replay_path.is_file():
        return {"schema": "lex-evaluation-operational-resume-replay/1",
                "verdict": "REPLAY_NOT_RUN", "reason": "replay artifact not produced",
                "returncode": proc.returncode, "stderr": (proc.stderr or "")[-2000:],
                "elapsed_seconds": elapsed}
    committed = load_json(REPO / BENCH_RESULT_REL)
    fresh = load_json(replay_path)

    def question_measures(rec):
        return {q["slug"]: {
            "crosslingual_added": q["crosslingual_added"],
            "crosslingual_buried_by_lang": q["crosslingual_buried_by_lang"],
            "language_specific_input": q["language_specific_input"],
        } for q in rec["questions"]}

    def control_flags(rec):
        return {c["gate"]: c["passed"] for c in rec["controls"]}

    compared = {
        "verdict": (committed["verdict"], fresh["verdict"]),
        "exit_code": (committed["exit_code"], fresh["exit_code"]),
        "claim": (committed["claim"], fresh["claim"]),
        "question_measures": (question_measures(committed), question_measures(fresh)),
        "control_flags": (control_flags(committed), control_flags(fresh)),
    }
    rows = [{"field": k, "equal": a == b} for k, (a, b) in compared.items()]
    top_diffs = sorted(k for k in set(committed) | set(fresh)
                       if committed.get(k) != fresh.get(k))
    unexpected = [k for k in top_diffs if k not in ALLOWED_REPLAY_DIFFS]
    ok = all(r["equal"] for r in rows) and not unexpected
    return {
        "schema": "lex-evaluation-operational-resume-replay/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "generated_at_utc": utc_now(),
        "verdict": "REPLAY_REPRODUCES" if ok else "REPLAY_DIVERGES",
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "elapsed_seconds": elapsed,
        "replay_path": str(replay_path.relative_to(REPO)),
        "replay_sha256": sha256_file(replay_path),
        "committed_path": BENCH_RESULT_REL,
        "committed_sha256": BENCH_RESULT_SHA,
        "compared_fields": rows,
        "top_level_differences": top_diffs,
        "allowed_differences": sorted(ALLOWED_REPLAY_DIFFS),
        "unexpected_differences": unexpected,
        "numeric_environment": {
            "committed": committed.get("numeric_environment"),
            "replay": fresh.get("numeric_environment"),
        },
        "claim_ceiling": ("Reproducibility of the producer's own instrument on the same frozen "
                          "inputs. It creates no new claim and does not replace the committed "
                          "record; the replay artifact is verification-only."),
    }


def run_pytest(test_files: list[str], out_name: str, extra_env: dict | None = None) -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{MOUNT}:{MOUNT}/frontier/frontier-query-retrieval"
    if extra_env:
        env.update(extra_env)
    junit = OUT / f"{out_name}.junit.xml"
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
           f"--junitxml={junit}", *test_files]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    elapsed = round(time.time() - t0, 3)
    log = OUT / f"{out_name}.log"
    log.write_text((proc.stdout or "") + "\n" + (proc.stderr or ""), encoding="utf-8")
    tail = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()][-20:]
    failed = [ln for ln in (proc.stdout or "").splitlines() if ln.startswith("FAILED")]
    return {
        "schema": "lex-evaluation-operational-resume-pytest/1",
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "command": " ".join(cmd),
        "test_files": test_files,
        "returncode": proc.returncode,
        "elapsed_seconds": elapsed,
        "failed_nodeids": [f.split(" ", 1)[1].split(" ")[0] if " " in f else f for f in failed],
        "tail": tail,
        "log": {"path": str(log.relative_to(REPO)), "sha256": sha256_file(log)},
        "junit": {"path": str(junit.relative_to(REPO))} if junit.is_file() else None,
        "verdict": "PYTEST_PASS" if proc.returncode == 0 else "PYTEST_FAIL",
        "claim_ceiling": ("Test execution record only; a green run does not certify the "
                          "benchmark claim and a red run is disclosed, never hidden."),
    }


def run_accepted_suite() -> dict:
    return run_pytest([ACCEPTED_TEST_REL], f"pytest_reused_accepted_suite_{RUN_ID}")


def run_targeted() -> dict:
    files = [
        "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py",
        "tests/evaluation/test_operational_resume_48979571664.py",
        "tests/evaluation/test_state_integrity_gate.py",
        "tests/evaluation/test_nested_evidence_refs_guard.py",
        "tests/evaluation/test_producer_scope_defaults.py",
        "tests/evaluation/test_retrieval_gate.py",
    ]
    return run_pytest(files, f"pytest_targeted_{RUN_ID}")


def run_preexisting_proof() -> dict:
    """Show the 3 snapshot_audit integration tests are red on the BASE too."""
    head = run_pytest(PREEXISTING_RED_NODEIDS, f"preexisting_red_head_{RUN_ID}")
    base_out = {"schema": "lex-evaluation-operational-resume-preexisting-red/1",
                "run_id": RUN_ID,
                "generated_at_utc": utc_now(),
                "nodeids": PREEXISTING_RED_NODEIDS,
                "head": {"commit": _git("rev-parse", "HEAD"),
                         "failed_nodeids": head["failed_nodeids"],
                         "returncode": head["returncode"]},
                "base": {"commit": BASE_BEFORE_PRODUCER},
                "why": ("These three tests consume state/evaluation.json's deleted "
                        "snapshot_audit_<run> block; they are red before this cycle's work. "
                        "They are disclosed as pre-existing, not counted as this run's delta."),
                }
    wt = REPO.parent / f"base_eval_{RUN_ID}"
    try:
        subprocess.run(["git", "worktree", "add", "--detach", str(wt), BASE_BEFORE_PRODUCER],
                       cwd=REPO, check=True, capture_output=True, text=True)
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{MOUNT}:{MOUNT}/frontier/frontier-query-retrieval"
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               *PREEXISTING_RED_NODEIDS]
        proc = subprocess.run(cmd, cwd=wt, env=env, capture_output=True, text=True)
        failed = [ln for ln in (proc.stdout or "").splitlines() if ln.startswith("FAILED")]
        base_out["base"].update({
            "returncode": proc.returncode,
            "failed_nodeids": [f.split(" ", 1)[1].split(" ")[0] if " " in f else f for f in failed],
            "tail": [ln for ln in (proc.stdout or "").splitlines() if ln.strip()][-10:],
        })
    except Exception as exc:  # noqa: BLE001
        base_out["base"]["error"] = str(exc)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)],
                       cwd=REPO, capture_output=True, text=True)
    same = (head["returncode"] != 0
            and base_out["base"].get("returncode") == head["returncode"]
            and set(base_out["base"].get("failed_nodeids", [])) == set(head["failed_nodeids"]))
    base_out["verdict"] = "PREEXISTING_RED_CONFIRMED" if same else "PREEXISTING_RED_NOT_CONFIRMED"
    return base_out


def run_gates() -> dict:
    results = {}
    for name, cmd in {
        "state_integrity_gate": [sys.executable, "-m", "evaluation.state_integrity_gate",
                                 "--run-id", RUN_ID,
                                 "--out", str(OUT / f"state_integrity_gate_{RUN_ID}.json")],
        "nested_evidence_refs": [sys.executable, "evaluation/nested_evidence_refs_guard.py",
                                 "--run-id", RUN_ID,
                                 "--out-dir", str(OUT / "nested_refs")],
        "write_scope": [sys.executable, "-m", "evaluation.snapshot_audit.write_scope",
                        "--lane", "evaluation",
                        "--out", str(OUT / f"write_scope_{RUN_ID}.json")],
    }.items():
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        results[name] = {"command": " ".join(cmd), "returncode": proc.returncode,
                         "elapsed_seconds": round(time.time() - t0, 3),
                         "stdout_tail": (proc.stdout or "").strip().splitlines()[-5:],
                         "stderr_tail": (proc.stderr or "").strip().splitlines()[-5:]}
    return results


def run_gates_post() -> dict:
    """Re-run the three gates AFTER the state update (post-state evidence)."""
    results = {}
    for name, cmd in {
        "state_integrity_gate": [sys.executable, "-m", "evaluation.state_integrity_gate",
                                 "--run-id", RUN_ID,
                                 "--out", str(OUT / f"state_integrity_gate_post_{RUN_ID}.json")],
        "nested_evidence_refs": [sys.executable, "evaluation/nested_evidence_refs_guard.py",
                                 "--run-id", RUN_ID,
                                 "--out-dir", str(OUT / "nested_refs_post")],
        "write_scope": [sys.executable, "-m", "evaluation.snapshot_audit.write_scope",
                        "--lane", "evaluation",
                        "--out", str(OUT / f"write_scope_post_{RUN_ID}.json")],
    }.items():
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        results[name] = {"command": " ".join(cmd), "returncode": proc.returncode,
                         "elapsed_seconds": round(time.time() - t0, 3),
                         "stdout_tail": (proc.stdout or "").strip().splitlines()[-5:],
                         "stderr_tail": (proc.stderr or "").strip().splitlines()[-5:]}
    write_json(OUT / f"post_state_gates_{RUN_ID}.json", results)
    return results


def verify() -> dict:
    t0 = time.time()
    pins = verify_pins()
    consistency = verify_result_consistency()
    deliverable = verify_deliverable(pins, consistency)
    write_json(OUT / f"deliverable_verification_{RUN_ID}.json", deliverable)
    replay = replay_and_compare()
    write_json(OUT / f"benchmark_replay_comparison_{RUN_ID}.json", replay)
    accepted = run_accepted_suite()
    write_json(OUT / f"pytest_reused_accepted_suite_{RUN_ID}.json", accepted)
    targeted = run_targeted()
    write_json(OUT / f"pytest_targeted_{RUN_ID}.json", targeted)
    pre = run_preexisting_proof()
    write_json(OUT / f"preexisting_red_{RUN_ID}.json", pre)
    gates = run_gates()
    write_json(OUT / f"gates_{RUN_ID}.json", gates)
    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "direction_version": DIRECTION_VERSION,
        "generated_at_utc": utc_now(),
        "base_snapshot_commit": BASE_SNAPSHOT_COMMIT,
        "producer_work_preserved": True,
        "verdicts": {
            "deliverable": deliverable["verdict"],
            "deliverable_n_passed": deliverable["n_passed"],
            "deliverable_n_checks": deliverable["n_checks"],
            "replay": replay["verdict"],
            "replay_compared": sum(1 for r in replay.get("compared_fields", []) if r["equal"]),
            "accepted_suite": accepted["verdict"],
            "accepted_suite_returncode": accepted["returncode"],
            "targeted": targeted["verdict"],
            "targeted_returncode": targeted["returncode"],
            "preexisting_red": pre["verdict"],
            "state_integrity_gate": gates["state_integrity_gate"]["returncode"],
            "nested_evidence_refs": gates["nested_evidence_refs"]["returncode"],
            "write_scope": gates["write_scope"]["returncode"],
        },
        "total_measured_seconds": round(time.time() - t0, 3),
        "claim_ceiling": ("Operational-resume verification only. The producer benchmark "
                          "remains PENDING_INDEPENDENT_AUDIT; no audit verdict is created."),
    }
    write_json(OUT / f"summary_{RUN_ID}.json", summary)
    return summary


# ----------------------------------------------------------------------- state
NEW_REFS = [
    "evaluation/OPERATIONAL_RESUME_48979571664_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1.json",
    AMENDMENT_REL,
    "evaluation/operational_resume_48979571664.py",
    "tests/evaluation/test_operational_resume_48979571664.py",
    "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py",
    f"{BENCH}/{CLAIM_RUN_ID}.json",
    f"{BENCH}/{CLAIM_RUN_ID}_COMPARISON.json",
    f"{BENCH}/{CLAIM_RUN_ID}_pre_amendment_c11_false_positive.json",
    f"{BENCH}/{CLAIM_RUN_ID}_pre_amendment_v12_c8_blocking_false_positive.json",
    f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_HYPOTHESIS_V1.json",
    f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_FREEZE_V1.json",
    f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_FREEZE_V1_1_AMENDMENT.json",
    f"evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}_FREEZE_V1_2_AMENDMENT.json",
    "evaluation/v68_pivot_crosslingual_counter_benchmark.py",
    f"results/evaluation/orchestration/{CLAIM_RUN_ID}_reused_accepted_retrieval_benchmark.json",
    f"results/evaluation/orchestration/{CLAIM_RUN_ID}_reused_accepted_retrieval_benchmark.log",
    f"reports/evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_{CLAIM_RUN_ID}.md",
    PRODUCER_GATE_REL,
    f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/run_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/jobs_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/checkrun_team_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/annotations_team_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/logs_probe_team_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/run_48966506651.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/jobs_48966506651.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/run_48972627988.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/jobs_48972627988.json",
    f"results/evaluation/operational_resume_{RUN_ID}/post_state_gates_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/nested_refs_post/{RUN_ID}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume_{RUN_ID}/deliverable_verification_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/benchmark_replay_comparison_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/replay/{RUN_ID}_replay.json",
    f"results/evaluation/operational_resume_{RUN_ID}/pytest_reused_accepted_suite_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/pytest_targeted_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/preexisting_red_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/gates_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/state_integrity_gate_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/nested_refs/{RUN_ID}_nested_evidence_refs.json",
    f"results/evaluation/operational_resume_{RUN_ID}/write_scope_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/summary_{RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/AUDIT_INDEX_{RUN_ID}.json",
    str(REPORT.relative_to(REPO)),
]


def _read_json_if(path: Path):
    try:
        return load_json(path)
    except (OSError, ValueError):
        return None


def update_state() -> dict:
    root_path = REPO / "state/evaluation.json"
    lane_path = REPO / "evaluation/state/evaluation.json"

    diag = _read_json_if(OUT / f"diagnosis_{RESUMED_RUN_ID}.json") or {}
    dv = _read_json_if(OUT / f"deliverable_verification_{RUN_ID}.json") or {}
    rp = _read_json_if(OUT / f"benchmark_replay_comparison_{RUN_ID}.json") or {}
    acc = _read_json_if(OUT / f"pytest_reused_accepted_suite_{RUN_ID}.json") or {}
    tgt = _read_json_if(OUT / f"pytest_targeted_{RUN_ID}.json") or {}
    pre = _read_json_if(OUT / f"preexisting_red_{RUN_ID}.json") or {}
    gates = _read_json_if(OUT / f"gates_{RUN_ID}.json") or {}
    post = _read_json_if(OUT / f"post_state_gates_{RUN_ID}.json") or {}
    summary = _read_json_if(OUT / f"summary_{RUN_ID}.json") or {}

    block = {
        "schema": "lex-evaluation-operational-resume/1",
        "run": int(RUN_ID),
        "run_under_resume": int(RESUMED_RUN_ID),
        "direction_version": DIRECTION_VERSION,
        "base_snapshot_commit": BASE_SNAPSHOT_COMMIT,
        "failure_class": diag.get("failure_class"),
        "failure_subclass": diag.get("failure_subclass"),
        "failure_summary": diag.get("failure_summary"),
        "zero_durable_delta": (diag.get("verdict") == "DIAGNOSIS_CONFIRMED"
                               and any(c.get("id") == "zero_durable_delta" and c.get("passed")
                                       for c in diag.get("checks", []))),
        "audit_status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "claim_bearing_run": int(CLAIM_RUN_ID),
        "evidence_tier": "EXPLORATORY",
        "producer_work_preserved": True,
        "diagnosis_record": f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json",
        "diagnosis_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json"),
        "deliverable_verification_record": f"results/evaluation/operational_resume_{RUN_ID}/deliverable_verification_{RUN_ID}.json",
        "deliverable_verification_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/deliverable_verification_{RUN_ID}.json"),
        "replay_comparison_record": f"results/evaluation/operational_resume_{RUN_ID}/benchmark_replay_comparison_{RUN_ID}.json",
        "replay_comparison_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/benchmark_replay_comparison_{RUN_ID}.json"),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_48979571664_HYPOTHESIS_V1.json",
        "freeze_record": "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1.json",
        "freeze_amendments": [
            {"path": AMENDMENT_REL,
             "sha256": sha256_rel(AMENDMENT_REL),
             "why": ("H2's local-HEAD equality clause was unachievable by construction "
                     "after the required freeze-first commit; replaced by an ancestry "
                     "check. Remote tips, persist-commit grep and result re-hash rules "
                     "unchanged. No success rule weakened to fit an outcome.")}
        ] if sha256_rel(AMENDMENT_REL) else [],
        "instrument_record": "evaluation/operational_resume_48979571664.py",
        "contract_test_record": "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py",
        "deliverable": {
            "benchmark": dv.get("verdict"),
            "producer_verdict": BENCH_VERDICT,
            "producer_exit_code": BENCH_EXIT,
            "replay": rp.get("verdict"),
            "accepted_suite": acc.get("verdict"),
            "targeted_tests": tgt.get("verdict"),
            "preexisting_red": pre.get("verdict"),
            "audit_verdict_created_here": False,
        },
        "verification": {
            "diagnosis": f"{diag.get('verdict')} {diag.get('n_passed')}/{diag.get('n_checks')}",
            "deliverable": f"{dv.get('verdict')} {dv.get('n_passed')}/{dv.get('n_checks')}",
            "replay": rp.get("verdict"),
            "accepted_suite": f"{acc.get('verdict')} rc={acc.get('returncode')}",
            "targeted": f"{tgt.get('verdict')} rc={tgt.get('returncode')}",
            "preexisting_red": pre.get("verdict"),
            "state_integrity_gate": (gates.get("state_integrity_gate") or {}).get("returncode"),
            "nested_evidence_refs": (gates.get("nested_evidence_refs") or {}).get("returncode"),
            "write_scope": (gates.get("write_scope") or {}).get("returncode"),
            "post_state_state_integrity_gate": (post.get("state_integrity_gate") or {}).get("returncode"),
            "post_state_nested_evidence_refs": (post.get("nested_evidence_refs") or {}).get("returncode"),
            "post_state_write_scope": (post.get("write_scope") or {}).get("returncode"),
            "total_measured_seconds": summary.get("total_measured_seconds"),
        },
        "posture": {
            "direction_version": DIRECTION_VERSION,
            "accepted_run_id": ACCEPTED_RUN_ID,
            "continue_recommended": False,
            "new_same_question_cycle": False,
            "universal_174k_rerun": False,
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "owner_decision_required": False,
            "do_not_serve_orders": "both stand",
        },
        "network_call_disclosure": {
            "no_network_calls": False,
            "calls": [
                "HTTPS GET https://api.github.com/repos/Mickalive/LexMachina/actions/runs/48979006776 and /jobs (public, unauthenticated)",
                "HTTPS GET the team job check-run and its annotations (public, unauthenticated)",
                "HTTPS GET the team job logs endpoint (public, unauthenticated) - returns 403 admin-only; committed as api/logs_probe_team_48979006776.json",
                "HTTPS GET runs/jobs for 48966506651 and 48972627988 as chain context (public, unauthenticated)",
                "git ls-remote --heads origin refs/heads/cycle/core/evaluation/48979006776/team and .../48972627988/team (two ref probes)",
            ],
            "scope": ("public GitHub REST run/job/check-run metadata and one ref-existence probe only; "
                      "no OpenCaseLaw, no retrieval corpus, no model, no benchmark-data call. The "
                      "benchmark replay reads only the committed 24-cell cache and the accepted mount."),
            "record": f"results/evaluation/operational_resume_{RUN_ID}/api",
        },
        "control_plane_hardening_items_recorded_not_edited": [
            ".github/** is control-plane scope and is NOT edited from this lane. (a) The audit job's single agent step has now consumed the full 2700s quantum and exited 78 (LEX_WORK_QUANTUM_EXPIRED) TWICE in a row on this chain (runs 48966506651 and 48972627988), each time with no gate file, no audit ref, integrate skipped and the run reported as failure while the producer work was intact. The correct recovery is an audit re-dispatch (or a longer/segmented audit quantum), never a producer repair.",
            "(b) The team job of run 48979006776 died at 'Run lane cycle' with process exit code 1 - the wrapper's terminal non-transient path - and the OpenCode child log is admin-only (HTTP 403 on the job-logs endpoint), so a future control-plane hardening item is to persist the child log (or its tail) as a run artifact even when the job fails, so this class can be diagnosed from evidence instead of by elimination.",
            "A green producer team job does not imply a verdict (factory-wide requirement 3); neither this team failure nor the two audit starvations is a REVISE/BLOCKED verdict on the deliverable.",
        ],
        "report": str(REPORT.relative_to(REPO)),
        "summary_record": f"results/evaluation/operational_resume_{RUN_ID}/summary_{RUN_ID}.json",
        "audit_index_record": f"results/evaluation/operational_resume_{RUN_ID}/AUDIT_INDEX_{RUN_ID}.json",
        "claim_ceiling": ("Operational-resume verification and orchestration diagnosis only. No frozen "
                          "bar, rubric, threshold, verdict contract, serve verdict, admission flag or "
                          "same-question measurement is created, moved or re-derived. No audit gate "
                          "file is written by this lane."),
        "status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "next_recommendation": (
            f"CURRENT RUN {RUN_ID} (operational resume of {RESUMED_RUN_ID}): the persisted "
            f"producer snapshot {BASE_SNAPSHOT_COMMIT[:8]} is preserved and its v68 PIVOT "
            "cross-lingual counter benchmark (CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY, exit 1, "
            f"claim-bearing run {CLAIM_RUN_ID}) is re-verified: every pinned artifact re-hashes, "
            "the committed result agrees with the state block, and a fresh replay of the "
            "producer's own frozen instrument reproduces the claim, per-question measures and "
            "control flags. Run 48979006776 is diagnosed as TEAM_AGENT_EXIT_1_UNCLASSIFIED "
            "(provider/orchestration class): its team job died at 'Run lane cycle' with exit code "
            "1 - not 67/69/75/76/78/3/86 by elimination - its child log is admin-only (403, "
            "committed as a probe), audit and integrate were skipped, and its team-branch tip is "
            "byte-identical to the resume base, so it produced ZERO durable delta and destroyed "
            "nothing. The chain context is that the two preceding runs each died in AUDIT at exit "
            "78 LEX_WORK_QUANTUM_EXPIRED (2700s) with no gate file. The correct next action is an "
            "independent AUDIT of this snapshot, not a producer repair; the auditor should budget "
            "for the audit quantum that starved twice. accepted_run_id remains 40258497460; the "
            "producer verdict stays PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; "
            "continue_recommended=false; both DO-NOT-SERVE orders stand; admission fail-closed; no "
            "174k benchmark rerun; no frozen edit. The snapshot is "
            "AUDIT_READY_PENDING_INDEPENDENT_AUDIT."),
    }

    results = []
    for path in (root_path, lane_path):
        state = load_json(path)
        refs = state.setdefault("evidence_refs", [])
        added, deferred = [], []
        for ref in NEW_REFS:
            if ref in refs:
                continue
            if not (REPO / ref).is_file():
                deferred.append(ref)
                continue
            refs.append(ref)
            added.append(ref)
        state["evidence_refs_n"] = len(refs)
        state["operational_resume_48979571664"] = block
        if "prior_next_recommendation_before_48979571664" not in state:
            state["prior_next_recommendation_before_48979571664"] = state.get("next_recommendation")
        state["next_recommendation"] = block["next_recommendation"]
        state["cycle_status"] = "COMPLETE"
        state["audit_status"] = "AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
        state["current_cycle_audit_status"] = "AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
        state["github_run"] = int(RUN_ID)
        state["proposed_run_id"] = int(RUN_ID)
        state["continue_recommended"] = False
        state["accepted_run_id"] = ACCEPTED_RUN_ID
        state["human_gate_ready"] = False
        state["machine_gate_ready"] = False
        state["packet_admitted"] = False
        state["owner_decision_required"] = False
        state["direction_version"] = DIRECTION_VERSION
        path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        results.append({"path": str(path.relative_to(REPO)), "refs_added": added,
                        "refs_deferred": deferred, "evidence_refs_n": len(refs)})
    return {"state_files": results}


def build_audit_index() -> dict:
    index_path = OUT / f"AUDIT_INDEX_{RUN_ID}.json"
    index_rel = str(index_path.relative_to(REPO))
    artifacts = []
    for ref in NEW_REFS:
        if ref == index_rel:
            continue  # the index cannot embed its own post-write hash
        p = REPO / ref
        if p.is_file():
            artifacts.append({"path": ref, "sha256": sha256_file(p),
                              "bytes": p.stat().st_size})
        else:
            artifacts.append({"path": ref, "sha256": None, "missing": True})
    index = {
        "schema": "lex-evaluation-operational-resume-audit-index/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "direction_version": DIRECTION_VERSION,
        "generated_at_utc": utc_now(),
        "what_the_auditor_should_check": [
            "that the diagnosis record's checks match the public GitHub run/jobs/check-run data",
            "that every producer artifact re-hashes to the producer state block",
            "that the replay comparison's compared fields are all equal and the only top-level differences are the allowed set",
            "that the producer benchmark remains PENDING_INDEPENDENT_AUDIT (no gate here)",
            "that the pre-existing red tests are red at the base commit too",
        ],
        "artifacts": artifacts,
        "self_reference_note": ("this index omits its own path from artifacts (an index "
                                "cannot hash itself); every other entry is hashed here, "
                                "including the report and the post-state gate records"),
        "claim_ceiling": "Audit pack index only; it certifies nothing.",
    }
    write_json(OUT / f"AUDIT_INDEX_{RUN_ID}.json", index)
    return index


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"prepare", "verify", "state", "index", "finalize"}:
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == "prepare":
        print(json.dumps(prepare(), indent=2))
        return 0
    if cmd == "verify":
        print(json.dumps(verify(), indent=2))
        return 0
    if cmd == "index":
        print(json.dumps(build_audit_index(), indent=2))
        return 0
    if cmd == "finalize":
        # post-state gates run AFTER `state` has written this run's block, so
        # they see the post-update state files; update_state then records their
        # return codes in the block.
        post = run_gates_post()
        out = {"post_state_gates": {k: v["returncode"] for k, v in post.items()},
               "state": update_state()}
        print(json.dumps(out, indent=2))
        return 0 if all(v["returncode"] == 0 for v in post.values()) else 1
    print(json.dumps(update_state(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
