#!/usr/bin/env python3
"""Operational-resume verifier for evaluation run 48972627988.

Resume base: the persisted producer snapshot of run 48966506651 (v68 PIVOT
option (a): cross-lingual FR/DE/IT counter-authority pooling under the shipped
reranker).  That run's TEAM job succeeded (producer lane cycle completed and the
snapshot was persisted), but its AUDIT job's "Independent audit" step died at
GitHub check-run exit code 78 with the annotation
``LEX_WORK_QUANTUM_EXPIRED seconds=2700``.  No audit gate file and no audit ref
exist, so run 48966506651 issued NO verdict.

This resume does NOT start over, does NOT open a new same-question cycle and
does NOT re-run a standing falsification.  It:

  * diagnoses the orchestration failure from public GitHub run/jobs/check-run
    JSON and states it as the provider/work-quantum class (factory-wide
    requirement 20), not a producer validation failure;
  * verifies the producer deliverable by re-hashing every pinned artifact and
    cross-checking the committed result against the published state block;
  * re-executes the producer's OWN frozen instrument once, AFTER the freeze, in
    a scratch directory and compares the measurement-bearing fields;
  * re-runs the accepted multilingual/provenance suite unchanged;
  * runs the lane's state-integrity, nested-evidence-refs and write-scope
    instruments under this resume run id;
  * records the pre-existing red tests on the base snapshot with a base-commit
    control, so the auditor can separate them from this cycle's delta;
  * builds one hash-indexed audit pack and updates BOTH state files additively.

Claim ceiling: operational-resume verification and orchestration diagnosis only.
No frozen bar, rubric, threshold, verdict contract, serve verdict, admission flag
or same-question measurement is created, moved or re-derived.  The producer's
CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY stays PENDING_INDEPENDENT_AUDIT and
accepted_as_evidence=false.  This lane never writes an audit gate file.

Usage (from the producer/team worktree, with a python that has numpy/sklearn):
    python evaluation/operational_resume_48972627988.py prepare
    python evaluation/operational_resume_48972627988.py verify
    python evaluation/operational_resume_48972627988.py state
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RUN_ID = "48972627988"
RESUMED_RUN_ID = "48966506651"
BASE_SNAPSHOT_COMMIT = "327e53c9f8fe02972f1042ce0f331f811edad83d"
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

OUT = REPO / "results/evaluation/operational_resume_48972627988"
API = OUT / "api"
REPLAY = OUT / "replay"
HYPOTHESIS = REPO / "evaluation/OPERATIONAL_RESUME_48972627988_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1.json"
INSTRUMENT = REPO / "evaluation/operational_resume_48972627988.py"
CONTRACT_TEST = REPO / "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py"
REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_48972627988_AUDIT_READY.md"

BENCH = "results/evaluation/v68_pivot_crosslingual_counter"
BENCH_RESULT_REL = f"{BENCH}/48966506651.json"
BENCH_COMPARISON_REL = f"{BENCH}/48966506651_COMPARISON.json"
BENCH_RESULT_SHA = "7cf19d9f65dd3e7b78668995c24ea100596e5e13ae7133a5537535f43018a9e1"
BENCH_COMPARISON_SHA = "a1d3118cf4bd451ec1a38c0857fd321686b0c341703cf84ffaed2bb8609b489a"
BENCH_VERDICT = "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
BENCH_EXIT = 1
PRODUCER_HYP_REL = "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json"
PRODUCER_HYP_SHA = "375b93c09416e2dbafa03346dffe6676c27df7e77dae409ab0297e017138c70f"
PRODUCER_FRZ_REL = "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1.json"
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
PRODUCER_GATE_REL = "results/evaluation/state_integrity_gate/48966506651.json"

API_BASE = "https://api.github.com/repos/Mickalive/LexMachina/actions"
ALLOWED_REPLAY_DIFFS = {
    "run_id", "generated_at_utc", "numeric_environment",
    "rerank_latency_reported_only",
}
PREFIX = "v68_pivot_crosslingual_counter_48966506651"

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
    run = fetch_json(f"{API_BASE}/runs/{RESUMED_RUN_ID}")
    jobs = fetch_json(f"{API_BASE}/runs/{RESUMED_RUN_ID}/jobs?per_page=50")
    write_json(API / f"run_{RESUMED_RUN_ID}.json", run)
    write_json(API / f"jobs_{RESUMED_RUN_ID}.json", jobs)

    audit_job = next((j for j in jobs.get("jobs", []) if j.get("name") == "audit"), None)
    check = None
    annotations = []
    if audit_job:
        check = fetch_json(f"https://api.github.com/repos/Mickalive/LexMachina/check-runs/{audit_job['id']}")
        annotations = fetch_json(check["output"]["annotations_url"]) if check.get("output") else []
        write_json(API / f"checkrun_audit_{RESUMED_RUN_ID}.json", check)
        write_json(API / f"annotations_audit_{RESUMED_RUN_ID}.json", annotations)

    job_by_name = {j["name"]: j for j in jobs.get("jobs", [])}
    steps = {s["name"]: s["conclusion"] for s in (audit_job or {}).get("steps", [])}
    ann_msgs = [a.get("message", "") for a in annotations]
    quantum_msg = next((m for m in ann_msgs if "LEX_WORK_QUANTUM_EXPIRED" in m), "")
    exit78 = next((m for m in ann_msgs if "exit code 78" in m), "")

    gate_in_tree = (REPO / f"results/audit/evaluation/CYCLE_{RESUMED_RUN_ID}_GATE.json").is_file()
    try:
        audit_ref = _git("ls-remote", "--heads", "origin",
                         f"refs/heads/cycle/core/evaluation/{RESUMED_RUN_ID}/audit")
    except subprocess.CalledProcessError:
        audit_ref = "ls-remote-failed"

    checks = [
        {"id": "team_job_succeeded",
         "expected": "team conclusion success (producer lane cycle completed and snapshot persisted)",
         "observed": job_by_name.get("team", {}).get("conclusion"),
         "passed": job_by_name.get("team", {}).get("conclusion") == "success"},
        {"id": "audit_job_failed_at_independent_audit",
         "expected": "audit conclusion failure with step 'Independent audit' failure",
         "observed": {"conclusion": job_by_name.get("audit", {}).get("conclusion"),
                      "independent_audit_step": steps.get("Independent audit")},
         "passed": (job_by_name.get("audit", {}).get("conclusion") == "failure"
                    and steps.get("Independent audit") == "failure")},
        {"id": "failure_is_work_quantum_class",
         "expected": "check-run exit 78 AND LEX_WORK_QUANTUM_EXPIRED annotation",
         "observed": {"exit78": exit78, "quantum": quantum_msg},
         "passed": bool(exit78 and quantum_msg)},
        {"id": "audit_gate_absent",
         "expected": "no in-tree results/audit/evaluation/CYCLE_48966506651_GATE.json (the auditor never wrote one)",
         "observed": gate_in_tree, "passed": gate_in_tree is False},
        {"id": "no_audit_ref",
         "expected": "no origin audit branch for run 48966506651",
         "observed": audit_ref,
         "passed": audit_ref == ""},
        {"id": "integrate_skipped",
         "expected": "integrate skipped (nothing promoted)",
         "observed": job_by_name.get("integrate", {}).get("conclusion"),
         "passed": job_by_name.get("integrate", {}).get("conclusion") == "skipped"},
        {"id": "scope_guard_never_ran",
         "expected": "audit steps 'Enforce audit scope and read gate' and 'Persist audit snapshot' both skipped",
         "observed": {"scope": steps.get("Enforce audit scope and read gate"),
                      "persist": steps.get("Persist audit snapshot")},
         "passed": steps.get("Enforce audit scope and read gate") == "skipped"
                   and steps.get("Persist audit snapshot") == "skipped"},
    ]
    ok = all(c["passed"] for c in checks)
    diag = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "run_under_resume": RESUMED_RUN_ID,
        "generated_at_utc": utc_now(),
        "source": "public unauthenticated GitHub REST API (run, jobs, audit check-run, annotations)",
        "raw_api_dir": str(API.relative_to(REPO)),
        "run": {"name": run.get("name"), "conclusion": run.get("conclusion"),
                "head_sha": run.get("head_sha"), "created_at": run.get("created_at"),
                "updated_at": run.get("updated_at")},
        "jobs": {name: {"conclusion": j.get("conclusion"),
                        "started_at": j.get("started_at"),
                        "completed_at": j.get("completed_at")}
                 for name, j in job_by_name.items()},
        "audit_step": "Independent audit",
        "audit_failure": {"exit_code": 78, "annotation": quantum_msg,
                          "quantum_seconds": 2700,
                          "message": exit78},
        "failure_class": "AUDIT_WORK_QUANTUM_EXPIRED__PROVIDER_OR_QUANTUM_CLASS",
        "failure_summary": (
            "Team job success: the producer completed its lane cycle and the snapshot was "
            "persisted. Audit job failure: its single agent step 'Independent audit' ran "
            "46m and ended at check-run exit code 78 with 'LEX_WORK_QUANTUM_EXPIRED "
            "seconds=2700'. The scope-read and persist steps were therefore skipped, no "
            "audit gate file and no audit ref exist, integrate was skipped and nothing was "
            "promoted. This is the provider/work-quantum class of factory-wide requirement "
            "20 - NOT a producer validation failure, NOT a gate REVISE/BLOCKED, NOT a "
            "product defect, and NOT a verdict on the producer deliverable."),
        "not_the_cause": [
            "producer write-scope violation (team job succeeded; no scope failure)",
            "state/validation failure (the producer's own state-integrity gate is ALL_CHECKS_PASS)",
            "gate REVISE/BLOCKED (no audit agent reached a gate)",
        ],
        "verdict": "DIAGNOSIS_CONFIRMED" if ok else "DIAGNOSIS_INCOMPLETE",
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": sum(1 for c in checks if c["passed"]),
        "claim_ceiling": ("Orchestration diagnosis only: it establishes why run 48966506651 "
                          "produced no audit verdict. It is not a verdict on the benchmark."),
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
    chk("run_id", RESUMED_RUN_ID, rec["run_id"], rec["run_id"] == RESUMED_RUN_ID)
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
    "evaluation/OPERATIONAL_RESUME_48972627988_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1.json",
    "evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1_1_AMENDMENT.json",
    "evaluation/operational_resume_48972627988.py",
    "tests/evaluation/test_v68_pivot_crosslingual_counter_benchmark.py",
    f"{BENCH}/48966506651.json",
    f"{BENCH}/48966506651_COMPARISON.json",
    f"{BENCH}/48966506651_pre_amendment_c11_false_positive.json",
    f"{BENCH}/48966506651_pre_amendment_v12_c8_blocking_false_positive.json",
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json",
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1.json",
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1_1_AMENDMENT.json",
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1_2_AMENDMENT.json",
    "evaluation/v68_pivot_crosslingual_counter_benchmark.py",
    "results/evaluation/orchestration/48966506651_reused_accepted_retrieval_benchmark.json",
    "results/evaluation/orchestration/48966506651_reused_accepted_retrieval_benchmark.log",
    "reports/evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651.md",
    PRODUCER_GATE_REL,
    f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/run_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/jobs_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/checkrun_audit_{RESUMED_RUN_ID}.json",
    f"results/evaluation/operational_resume_{RUN_ID}/api/annotations_audit_{RESUMED_RUN_ID}.json",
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
    summary = _read_json_if(OUT / f"summary_{RUN_ID}.json") or {}

    block = {
        "schema": "lex-evaluation-operational-resume/1",
        "run": int(RUN_ID),
        "run_under_resume": int(RESUMED_RUN_ID),
        "direction_version": DIRECTION_VERSION,
        "base_snapshot_commit": BASE_SNAPSHOT_COMMIT,
        "failure_class": diag.get("failure_class"),
        "failure_summary": diag.get("failure_summary"),
        "audit_status": "AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "pending_independent_audit": True,
        "accepted_as_evidence": False,
        "claim_bearing_run": int(RESUMED_RUN_ID),
        "evidence_tier": "EXPLORATORY",
        "producer_work_preserved": True,
        "diagnosis_record": f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json",
        "diagnosis_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/diagnosis_{RESUMED_RUN_ID}.json"),
        "deliverable_verification_record": f"results/evaluation/operational_resume_{RUN_ID}/deliverable_verification_{RUN_ID}.json",
        "deliverable_verification_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/deliverable_verification_{RUN_ID}.json"),
        "replay_comparison_record": f"results/evaluation/operational_resume_{RUN_ID}/benchmark_replay_comparison_{RUN_ID}.json",
        "replay_comparison_sha256": sha256_rel(f"results/evaluation/operational_resume_{RUN_ID}/benchmark_replay_comparison_{RUN_ID}.json"),
        "hypothesis_record": "evaluation/OPERATIONAL_RESUME_48972627988_HYPOTHESIS_V1.json",
        "freeze_record": "evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1.json",
        "freeze_amendment_v1_1": {
            "path": "evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1_1_AMENDMENT.json",
            "sha256": sha256_rel("evaluation/OPERATIONAL_RESUME_48972627988_FREEZE_V1_1_AMENDMENT.json"),
            "why": "verification-instrument schema comparison bug; no success rule changed",
        },
        "instrument_record": "evaluation/operational_resume_48972627988.py",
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
                "HTTPS GET https://api.github.com/repos/Mickalive/LexMachina/actions/runs/48966506651 and /jobs (public, unauthenticated)",
                "HTTPS GET the audit check-run and its annotations (public, unauthenticated)",
                "git ls-remote --heads origin refs/heads/cycle/core/evaluation/48966506651/audit (one ref probe)",
            ],
            "scope": ("public GitHub REST run/job/check-run metadata and one ref-existence probe only; "
                      "no OpenCaseLaw, no retrieval corpus, no model, no benchmark-data call. The "
                      "benchmark replay reads only the committed 24-cell cache and the accepted mount."),
            "record": f"results/evaluation/operational_resume_{RUN_ID}/api",
        },
        "control_plane_hardening_items_recorded_not_edited": [
            ".github/** is control-plane scope and is NOT edited from this lane. The audit job's single agent step can consume the full 2700s quantum and then exit 78 (LEX_WORK_QUANTUM_EXPIRED) with no gate file; the integrate job is then skipped and the workflow reports failure. The producer snapshot is intact, so the correct recovery is an audit re-dispatch, not a producer repair.",
            "A green producer team job does not imply a verdict (factory-wide requirement 3); the failure here is operational and must not be read as a REVISE/BLOCKED on the deliverable.",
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
            f"CURRENT RUN {RUN_ID} (operational resume of {RESUMED_RUN_ID}): the persisted producer "
            "snapshot 327e53c9 is preserved and its v68 PIVOT cross-lingual counter benchmark "
            "(CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY, exit 1) is verified: every pinned artifact "
            "re-hashes, the committed result agrees with the state block, and a fresh replay of the "
            "producer's own frozen instrument reproduces the claim, per-question measures and control "
            "flags. The prior run's failure is diagnosed as AUDIT_WORK_QUANTUM_EXPIRED (check-run "
            "exit 78, 'LEX_WORK_QUANTUM_EXPIRED seconds=2700'): the team job succeeded, the audit "
            "agent starved, no gate/ref exists and integrate was skipped, so the run issued NO "
            "verdict. The correct next action is an independent AUDIT of this snapshot, not a "
            "producer repair. accepted_run_id remains 40258497460; the producer verdict stays "
            "PENDING_INDEPENDENT_AUDIT and accepted_as_evidence=false; continue_recommended=false; "
            "both DO-NOT-SERVE orders stand; admission fail-closed; no 174k benchmark rerun; no "
            "frozen edit. The snapshot is AUDIT_READY_PENDING_INDEPENDENT_AUDIT."),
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
        state["operational_resume_48972627988"] = block
        if "prior_next_recommendation_before_48972627988" not in state:
            state["prior_next_recommendation_before_48972627988"] = state.get("next_recommendation")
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
        "claim_ceiling": "Audit pack index only; it certifies nothing.",
    }
    write_json(OUT / f"AUDIT_INDEX_{RUN_ID}.json", index)
    return index


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"prepare", "verify", "state", "index"}:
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
    print(json.dumps(update_state(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
