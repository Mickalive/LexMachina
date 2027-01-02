#!/usr/bin/env python3
"""Operational-resume verifier and diagnosis for evaluation run 53225440517.

Resume base: the persisted producer snapshot of run 53224933813 (commit
026a51d6), whose producer team job succeeded and whose independent-audit job
failed at step 5 'Independent audit' (~16s) with steps 6-7 and integrate
skipped.

This instrument is operational only.  It does NOT open a new same-question
evaluation cycle, does NOT execute the v68 ordered item-(2) conditional
re-measure, does NOT re-run the standing falsification as new claim-bearing
evidence, and touches no frozen bar, rubric, threshold or verdict contract.

It produces, under results/evaluation/operational_resume_53225440517/:
  * public API envelopes for runs 53224933813 and 53225440517;
  * a diagnosis of the 53224933813 failure and of the snapshot's state/schema
    defects;
  * one post-freeze replay of the committed wrapper into the replay/
    subdirectory, and a field-by-field comparison against the committed engine
    record and the committed lossy wrapper projection;
  * a deliverable verification and an append-only correction-of-record;
  * a read-only set-relation check of the v68 item-(2) preconditions on the
    current mounted product bytes.

Run: python3 evaluation/operational_resume_53225440517.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RUN_ID = "53225440517"
RESUMED_RUN_ID = "53224933813"
SNAPSHOT_COMMIT = "026a51d6b931bfecbcbf068f66059cb4b952d46d"
PRIOR_SNAPSHOT_COMMIT = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
DIRECTION_VERSION = 68
ACCEPTED_RUN_ID = 40258497460

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = REPO / "results/evaluation/operational_resume_53225440517"
API = OUT / "api"
REPLAY_DIR = OUT / "replay"
HYPOTHESIS = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V3.json"
INSTRUMENT = REPO / "evaluation/operational_resume_53225440517.py"
TEST_FILE = REPO / "tests/evaluation/test_operational_resume_53225440517.py"

SNAP_WRAPPER = REPO / "results/evaluation/minimal_ca_falsify_benchmark/53224933813.json"
SNAP_ENGINE = REPO / "results/evaluation/minimal_ca_falsify_benchmark/53224933813_engine_mapping_free_recall_falsifier.json"
SNAP_REPORT = REPO / "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md"
WRAPPER_SRC = REPO / "evaluation/minimal_ca_falsify_benchmark.py"
ENGINE_SRC = REPO / "evaluation/mapping_free_recall_falsifier.py"
ENGINE_HYP = REPO / "evaluation/MAPPING_FREE_RECALL_FALSIFIER_HYPOTHESIS_V1.json"
ENGINE_FREEZE = REPO / "evaluation/MAPPING_FREE_RECALL_FALSIFIER_FREEZE_RECORD.json"
RULES_LABEL = REPO / "evaluation/frozen_bars/RULES_LABEL.json"
RULES_GEOMETRY = REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"
RETRIEVAL_SPEC = REPO / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
STATE_SPEC = REPO / "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json"
PRE_STATE_GATE = OUT / "pre_state_integrity_gate.json"
REPRO_SCOPE = OUT / "write_scope_repro_53224933813.json"
PRIOR_GATE = REPO / "results/evaluation/v68_item2_precondition_gate/50370939399.json"
MOUNT = Path("/tmp/lex_accepted/product")

SNAP_WRAPPER_SHA = "612c4a172f9cf3f88e50acf050b8ad771e42cb459af71a1a34ae243da3567a3c"
SNAP_ENGINE_SHA = "be345b8bb74e1fdb6ce846d38e01bada8bf28c2980088a08890534a14b3a1fa7"
SNAP_REPORT_SHA = "0ea8f205f2ddeaa74a08ac0ff19fb3d0e1a39c04eadefa9196c6bfef0988e63a"
WRAPPER_SHA = "d06909e9f4d965cb205ba660a639abc5ff8cb5f35b9a3ae111812373b2498ba4"
ENGINE_SHA = "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302"
ENGINE_HYP_SHA = "d1135f9f919140a30dd31250cdb2e782fc3b32a74e39472a24d31560d7de009d"
ENGINE_FREEZE_SHA = "431aa87b8abeaec3b849d66bce7c0d6b1bcb1ea0fdd5f31bef4b3da122d229f5"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
RULES_GEOMETRY_SHA = "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
RETRIEVAL_SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
ACCEPTED_FAMILY_SRC = REPO / "evaluation/counter_evidence_quality_benchmark.py"
ACCEPTED_FAMILY_SHA = "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=False) + "\n"
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(name: str, ok: bool, **detail) -> dict:
    return {"check": name, "passed": bool(ok), "detail": detail}


def run_cmd(argv: list[str], timeout: int = 600) -> tuple[int, str, str, float]:
    t0 = time.monotonic()
    p = subprocess.run(argv, cwd=str(REPO), capture_output=True, text=True,
                       timeout=timeout)
    return p.returncode, p.stdout, p.stderr, round(time.monotonic() - t0, 3)


def git(*args: str, timeout: int = 120) -> tuple[int, str, str]:
    p = subprocess.run(["git", *args], cwd=str(REPO), capture_output=True,
                       text=True, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def job(jobs: dict, name: str) -> dict:
    for j in jobs.get("jobs", []):
        if j.get("name") == name:
            return j
    return {}


def step(j: dict, name: str) -> dict:
    for s in j.get("steps", []):
        if s.get("name") == name:
            return s
    return {}


def secs(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds()


def verify_freeze() -> dict:
    """Fail closed (exit 2) on any freeze/pin mismatch."""
    if not FREEZE.is_file() or not HYPOTHESIS.is_file() or not INSTRUMENT.is_file():
        return {"ok": False, "error": "freeze/hypothesis/instrument missing"}
    frz = load_json(FREEZE)
    checks = [
        ("hypothesis_sha_pinned", sha256_file(HYPOTHESIS) == frz.get("hypothesis", {}).get("sha256")),
        ("instrument_sha_pinned", sha256_file(INSTRUMENT) == frz.get("instrument", {}).get("sha256")),
        ("test_sha_pinned", sha256_file(TEST_FILE) == frz.get("contract_test", {}).get("sha256")),
        ("snapshot_wrapper_sha", sha256_file(SNAP_WRAPPER) == SNAP_WRAPPER_SHA),
        ("snapshot_engine_sha", sha256_file(SNAP_ENGINE) == SNAP_ENGINE_SHA),
        ("snapshot_report_sha", sha256_file(SNAP_REPORT) == SNAP_REPORT_SHA),
        ("wrapper_sha", sha256_file(WRAPPER_SRC) == WRAPPER_SHA),
        ("engine_sha", sha256_file(ENGINE_SRC) == ENGINE_SHA),
        ("engine_hypothesis_sha", sha256_file(ENGINE_HYP) == ENGINE_HYP_SHA),
        ("engine_freeze_sha", sha256_file(ENGINE_FREEZE) == ENGINE_FREEZE_SHA),
        ("rules_label_sha", sha256_file(RULES_LABEL) == RULES_LABEL_SHA),
        ("rules_geometry_sha", sha256_file(RULES_GEOMETRY) == RULES_GEOMETRY_SHA),
        ("retrieval_spec_sha", sha256_file(RETRIEVAL_SPEC) == RETRIEVAL_SPEC_SHA),
    ]
    rows = [{"check": n, "passed": bool(ok)} for n, ok in checks]
    return {"ok": all(r["passed"] for r in rows), "checks": rows,
            "freeze_sha256": sha256_file(FREEZE),
            "hypothesis_sha256": sha256_file(HYPOTHESIS),
            "instrument_sha256": sha256_file(INSTRUMENT)}


def capture_api(kind: str, run_id: str) -> dict:
    API.mkdir(parents=True, exist_ok=True)
    path = API / f"{kind}_{run_id}_api.json"
    suffix = "/jobs?per_page=100" if kind == "jobs" else ""
    url = f"https://api.github.com/repos/Mickalive/LexMachina/actions/runs/{run_id}{suffix}"
    proc = subprocess.run(["curl", "-sf", "--max-time", "30", url],
                          capture_output=True, timeout=60)
    if proc.returncode == 0 and proc.stdout:
        path.write_bytes(proc.stdout)
        return {"path": str(path.relative_to(REPO)), "source": "public_unauthenticated_rest_capture",
                "network": True, "url": url, "envelope": json.loads(proc.stdout)}
    if path.is_file():
        return {"path": str(path.relative_to(REPO)), "source": "committed_envelope_replay",
                "network": False, "envelope": load_json(path)}
    return {"path": None, "source": "unavailable", "network": False,
            "fetch_error": f"curl rc={proc.returncode}"}


def logs_http_status(run_id: str) -> int | None:
    url = f"https://api.github.com/repos/Mickalive/LexMachina/actions/runs/{run_id}/logs"
    proc = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                           "--max-time", "20", url], capture_output=True, text=True,
                          timeout=40)
    try:
        return int(proc.stdout.strip()) if proc.stdout.strip() else None
    except ValueError:
        return None


def audit_branch_probe(run_id: str) -> dict:
    ref = f"refs/heads/cycle/core/evaluation/{run_id}/audit"
    rc, out, err = git("ls-remote", "--heads", "origin", ref)
    if rc != 0:
        return {"ref": ref, "exists": None, "error": err}
    return {"ref": ref, "exists": bool(out), "stdout": out or "(empty)"}


def git_show_json(rev: str, rel: str) -> dict | None:
    rc, out, _ = git("show", f"{rev}:{rel}")
    if rc != 0:
        return None
    try:
        return json.loads(out)
    except Exception:
        return None


def replay_stage() -> dict:
    """Post-freeze verification replay of the committed wrapper into replay/."""
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    rc, stdout, stderr, wall = run_cmd([
        sys.executable, "-m", "evaluation.minimal_ca_falsify_benchmark",
        "--run-id", RUN_ID, "--out-dir", str(REPLAY_DIR),
        "--report-dir", str(REPLAY_DIR),
    ], timeout=300)
    replay_record_path = REPLAY_DIR / f"{RUN_ID}.json"
    replay_engine_path = REPLAY_DIR / f"{RUN_ID}_engine_mapping_free_recall_falsifier.json"
    replay_report_path = REPLAY_DIR / f"RETRIEVAL_CA_BENCHMARK_{RUN_ID}.md"
    return {
        "command": ("python3 -m evaluation.minimal_ca_falsify_benchmark --run-id "
                    f"{RUN_ID} --out-dir {REPLAY_DIR.relative_to(REPO)} "
                    f"--report-dir {REPLAY_DIR.relative_to(REPO)}"),
        "returncode": rc, "stdout": stdout, "stderr": stderr,
        "wall_seconds": round(time.monotonic() - t0, 3),
        "record_path": str(replay_record_path.relative_to(REPO)),
        "engine_path": str(replay_engine_path.relative_to(REPO)),
        "report_path": str(replay_report_path.relative_to(REPO)),
        "record_sha256": sha256_file(replay_record_path),
        "engine_sha256": sha256_file(replay_engine_path),
    }


def compare_records(replay: dict) -> dict:
    snap_w = load_json(SNAP_WRAPPER)
    rep_w = load_json(REPLAY_DIR / f"{RUN_ID}.json") if (REPLAY_DIR / f"{RUN_ID}.json").is_file() else {}
    snap_e = load_json(SNAP_ENGINE)
    rep_e = load_json(REPLAY_DIR / f"{RUN_ID}_engine_mapping_free_recall_falsifier.json") if (REPLAY_DIR / f"{RUN_ID}_engine_mapping_free_recall_falsifier.json").is_file() else {}

    excluded_engine = {
        "run_id": "expected to differ (verification replay run id)",
        "generated_at_utc": "expected to differ (wall clock)",
        "numeric_environment": "platform string differs across runner images (aws vs azure); all other keys compared",
    }
    engine_diffs = []
    for k in sorted(set(snap_e) | set(rep_e)):
        if k in excluded_engine:
            continue
        if snap_e.get(k) != rep_e.get(k):
            engine_diffs.append({"field": k, "snapshot": snap_e.get(k), "replay": rep_e.get(k)})
    numeric_same_except_platform = (
        {k: v for k, v in (snap_e.get("numeric_environment") or {}).items() if k != "platform"}
        == {k: v for k, v in (rep_e.get("numeric_environment") or {}).items() if k != "platform"}
    )

    missing = sorted(set(rep_w) - set(snap_w))
    extra = sorted(set(snap_w) - set(rep_w))
    expected_missing = [
        "analyst_mapping_not_consumed", "drift_guard", "engine_entry_point",
        "engine_exit_code_before_drift_guard", "engine_record_path",
        "engine_verdict_before_drift_guard", "entry_point", "freeze_record",
        "frozen_hypothesis", "frozen_label_rubric", "frozen_spec",
        "input_drift_invalidates_run", "rehash_after_execution",
        "rehash_before_execution", "retraction_provenance", "reuse_declaration",
        "wrapper_instrument",
    ]
    expected_extra = ["failed_gates_detail", "falsification_proven", "reason"]
    shared_scalars = [
        "schema", "lane", "direction_version", "verdict", "exit_code",
        "engine_invoked_run", "run_valid", "input_drift", "n_questions_measured",
        "n_gates", "n_passed", "n_failed", "n_reported", "product_mount",
        "product_mount_head", "packets_measured", "human_gate_ready",
        "packet_admitted", "machine_gate_ready", "ready_for_owner_session",
        "no_new_thresholds", "no_174k_benchmark_rerun", "claim_ceiling",
    ]
    scalar_diffs = [k for k in shared_scalars if snap_w.get(k) != rep_w.get(k)]

    snap_gate_pairs = [(g.get("gate"), g.get("passed")) for g in (snap_w.get("gates") or [])]
    rep_gate_pairs = [(g.get("gate"), g.get("passed")) for g in (rep_w.get("gates") or [])]
    snap_failed_names = list(snap_w.get("failed_gates") or [])
    rep_failed_names = [g.get("gate") if isinstance(g, dict) else g
                        for g in (rep_w.get("failed_gates") or [])]

    snap_pq = {x.get("qid"): x for x in (snap_w.get("per_question") or [])}
    rep_pq = {x.get("qid"): x for x in (rep_w.get("per_question") or [])}
    # Fields common to both schemas (the snapshot projection carries a different
    # per-question row shape than the committed wrapper contract).
    pq_common_fields = ["qid", "concepts", "concepts_with_zero_rows"]
    pq_diffs = []
    for qid, srow in snap_pq.items():
        rrow = rep_pq.get(qid) or {}
        for f in pq_common_fields:
            if srow.get(f) != rrow.get(f):
                pq_diffs.append({"qid": qid, "field": f,
                                 "snapshot": srow.get(f), "replay": rrow.get(f)})

    snap_pq_only = sorted(
        set().union(*[set(r) for r in snap_pq.values()])
        - set().union(*[set(r) for r in rep_pq.values()]))
    rep_pq_only = sorted(
        set().union(*[set(r) for r in rep_pq.values()])
        - set().union(*[set(r) for r in snap_pq.values()]))

    snap_adm = snap_w.get("admissibility") or {}
    rep_adm = rep_w.get("admissibility") or {}
    adm_scalar_same = all(snap_adm.get(k) == rep_adm.get(k) for k in
                          ("rule", "n_pairs_enumerated", "n_pairs_admissible"))

    # The snapshot projection's per-question rows add derived/global aggregates;
    # verify they are internally consistent with the shared arrays and the
    # global admissibility counts rather than pretending they are wrapper keys.
    pq_derived_diffs = []
    for qid, srow in snap_pq.items():
        expected = {
            "n_concepts": len(srow.get("concepts") or []),
            "n_zero": len(srow.get("concepts_with_zero_rows") or []),
            "admitted_pairs": rep_adm.get("n_pairs_admissible"),
            "admissibility_n_admissible": rep_adm.get("n_pairs_admissible"),
            "admissibility_n_enumerated": rep_adm.get("n_pairs_enumerated"),
        }
        for f, val in expected.items():
            if srow.get(f) != val:
                pq_derived_diffs.append({"qid": qid, "field": f,
                                          "snapshot": srow.get(f),
                                          "expected_from_shared": val})

    checks = [
        check("replay_process_exit_is_1", replay.get("returncode") == 1,
              exit_code=replay.get("returncode"), stderr_tail=(replay.get("stderr") or "")[-300:]),
        check("replay_record_written", (REPLAY_DIR / f"{RUN_ID}.json").is_file()),
        check("replay_engine_record_written", (REPLAY_DIR / f"{RUN_ID}_engine_mapping_free_recall_falsifier.json").is_file()),
        check("replay_verdict_product_falsified", rep_w.get("verdict") == "PRODUCT_FALSIFIED"
              and rep_e.get("verdict") == "PRODUCT_FALSIFIED",
              wrapper_verdict=rep_w.get("verdict"), engine_verdict=rep_e.get("verdict")),
        check("engine_records_identical_modulo_run_clock_environment",
              not engine_diffs, n_diffs=len(engine_diffs), diffs=engine_diffs[:10],
              excluded=excluded_engine,
              numeric_environment_same_except_platform=numeric_same_except_platform),
        check("shared_wrapper_scalar_fields_identical", not scalar_diffs,
              n_compared=len(shared_scalars), diffs=scalar_diffs),
        check("snapshot_wrapper_missing_exact_17_fields",
              missing == expected_missing, missing=missing,
              expected=expected_missing),
        check("snapshot_wrapper_has_exact_3_extra_fields",
              extra == expected_extra, extra=extra, expected=expected_extra),
        check("snapshot_failed_gates_lost_measured_objects",
              all(isinstance(x, str) for x in (snap_w.get("failed_gates") or []))
              and all(isinstance(x, dict) and "measured" in x and "detail" in x
                      for x in (rep_w.get("failed_gates") or [])),
              snapshot_type="list[str]", replay_type="list[dict with measured/detail]"),
        check("failed_gate_ids_match", snap_failed_names == rep_failed_names,
              snapshot=snap_failed_names, replay=rep_failed_names),
        check("gate_identity_and_status_match", snap_gate_pairs == rep_gate_pairs,
              n_gates_snapshot=len(snap_gate_pairs), n_gates_replay=len(rep_gate_pairs)),
        check("per_question_common_fields_match", not pq_diffs,
              n_questions=len(snap_pq), compared_fields=pq_common_fields,
              diffs=pq_diffs[:10],
              snapshot_only_fields=snap_pq_only,
              replay_only_fields=rep_pq_only),
        check("snapshot_per_question_derived_aggregates_consistent",
              not pq_derived_diffs, diffs=pq_derived_diffs[:10]),
        check("admissibility_scalar_counts_match", adm_scalar_same,
              snapshot={k: snap_adm.get(k) for k in ("n_pairs_enumerated", "n_pairs_admissible")},
              replay={k: rep_adm.get(k) for k in ("n_pairs_enumerated", "n_pairs_admissible")}),
        check("non_vacuity_matches", snap_w.get("non_vacuity") == rep_w.get("non_vacuity")),
        check("replay_no_input_drift", rep_w.get("input_drift") == [], input_drift=rep_w.get("input_drift")),
    ]
    n_failed = sum(1 for c in checks if not c["passed"])
    if n_failed:
        verdict = "REPLAY_COMPARISON_FAILED"
    else:
        verdict = "REPLAY_REPRODUCES_ENGINE_RECORD; SNAPSHOT_WRAPPER_RECORD_IS_NONCONFORMANT_LOSSY_PROJECTION"
    out = {
        "schema": "lex-evaluation-operational-resume-replay-comparison/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED_RUN_ID,
        "generated_at_utc": now_utc(),
        "snapshot_commit": SNAPSHOT_COMMIT,
        "committed_wrapper_record": {"path": str(SNAP_WRAPPER.relative_to(REPO)),
                                      "sha256": SNAP_WRAPPER_SHA,
                                      "n_keys": len(snap_w)},
        "committed_engine_record": {"path": str(SNAP_ENGINE.relative_to(REPO)),
                                     "sha256": SNAP_ENGINE_SHA,
                                     "n_keys": len(snap_e)},
        "replay": replay,
        "excluded_fields_with_reason": excluded_engine,
        "missing_wrapper_fields": missing,
        "extra_snapshot_wrapper_fields": extra,
        "snapshot_per_question_only_fields": snap_pq_only,
        "replay_per_question_only_fields": rep_pq_only,
        "snapshot_failed_gates_representation": "list[str]",
        "replay_failed_gates_representation": "list[dict] with measured/detail",
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": n_failed,
        "verdict": verdict,
        "claim_ceiling": ("Operational verification replay of the committed wrapper on "
                          "already-committed bytes; NOT a new falsification, NOT a re-score, "
                          "NOT a bar movement and NOT a serve verdict. The snapshot engine "
                          "record remains the committed measurement of run 53224933813."),
    }
    write_json(OUT / f"benchmark_replay_comparison_{RUN_ID}.json", out)
    return out


def diagnosis_stage(api_run: dict, api_jobs: dict, replay_cmp: dict) -> dict:
    run_env = api_run.get("envelope") or {}
    jobs_env = api_jobs.get("envelope") or {}
    team = job(jobs_env, "team")
    audit = job(jobs_env, "audit")
    integrate = job(jobs_env, "integrate")
    resilience = job(jobs_env, "resilience")
    audit_step = step(audit, "Independent audit")
    s6 = step(audit, "Enforce audit scope and read gate")
    s7 = step(audit, "Persist audit snapshot")
    team_steps = {s.get("name"): s.get("conclusion") for s in team.get("steps", [])}
    audit_secs = secs(audit_step.get("started_at"), audit_step.get("completed_at"))

    # Byte-faithful write-scope re-execution on the snapshot commit pair.
    scope_rc, scope_out, scope_err, scope_secs = run_cmd([
        sys.executable, "-m", "evaluation.snapshot_audit.write_scope",
        "--lane", "evaluation", "--repro-from-git", PRIOR_SNAPSHOT_COMMIT,
        SNAPSHOT_COMMIT, "--out", str(REPRO_SCOPE),
    ])
    scope = load_json(REPRO_SCOPE) if REPRO_SCOPE.is_file() else {}
    scope_v = scope.get("verdict") or {}
    branch = audit_branch_probe(RESUMED_RUN_ID)
    logs_status = logs_http_status(RESUMED_RUN_ID)

    snap_root = git_show_json(SNAPSHOT_COMMIT, "state/evaluation.json") or {}
    snap_lane = git_show_json(SNAPSHOT_COMMIT, "evaluation/state/evaluation.json") or {}
    snap_root_refs = snap_root.get("evidence_refs") or []
    snap_lane_refs = snap_lane.get("evidence_refs") or []
    snapshot_refs = [
        "results/evaluation/minimal_ca_falsify_benchmark/53224933813.json",
        "results/evaluation/minimal_ca_falsify_benchmark/53224933813_engine_mapping_free_recall_falsifier.json",
        "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md",
    ]
    pre_gate = load_json(PRE_STATE_GATE) if PRE_STATE_GATE.is_file() else {}

    snap_w = load_json(SNAP_WRAPPER)
    missing = sorted(set((load_json(REPLAY_DIR / f"{RUN_ID}.json")).keys()) - set(snap_w))
    extra = sorted(set(snap_w) - set((load_json(REPLAY_DIR / f"{RUN_ID}.json")).keys()))
    report_text = SNAP_REPORT.read_text(encoding="utf-8") if SNAP_REPORT.is_file() else ""
    report_overclaim = (
        "full provenance layer restored, audit F5" in report_text
        and "Frozen hypothesis SHA256: d1135f9f" in report_text
        and "frozen_hypothesis" not in snap_w
    )

    checks = [
        check("run_53224933813_metadata", run_env.get("id") == int(RESUMED_RUN_ID)
              and run_env.get("conclusion") == "failure",
              run_id=run_env.get("id"), conclusion=run_env.get("conclusion"),
              run_name=run_env.get("name"), event=run_env.get("event"),
              head_sha=run_env.get("head_sha")),
        check("team_job_succeeded", team.get("conclusion") == "success",
              conclusion=team.get("conclusion"),
              steps=team_steps),
        check("team_lane_cycle_succeeded", team_steps.get("Run lane cycle") == "success"),
        check("team_state_validation_succeeded",
              team_steps.get("Validate active MVP producer state") == "success"),
        check("team_junk_clean_succeeded", team_steps.get("Clean generated junk") == "success"),
        check("team_write_scope_enforcement_passed",
              team_steps.get("Enforce lane write scope") == "success"),
        check("team_snapshot_persisted", team_steps.get("Persist team snapshot") == "success"),
        check("audit_job_failed_at_independent_audit",
              audit.get("conclusion") == "failure"
              and audit_step.get("conclusion") == "failure"
              and audit_step.get("number") == 5,
              audit_conclusion=audit.get("conclusion"),
              step_number=audit_step.get("number"),
              step_name=audit_step.get("name"),
              step_conclusion=audit_step.get("conclusion"),
              duration_seconds=audit_secs),
        check("audit_steps_6_and_7_skipped", s6.get("conclusion") == "skipped"
              and s7.get("conclusion") == "skipped",
              step6=s6.get("conclusion"), step7=s7.get("conclusion")),
        check("integrate_skipped", integrate.get("conclusion") == "skipped",
              conclusion=integrate.get("conclusion")),
        check("resilience_succeeded_dispatched_resume", resilience.get("conclusion") == "success",
              conclusion=resilience.get("conclusion")),
        check("no_audit_branch_for_resumed_run", branch.get("exists") is False,
              ref=branch.get("ref"), exists=branch.get("exists")),
        check("no_audit_gate_in_tree",
              not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED_RUN_ID}_GATE.json").is_file()),
        check("audit_failure_not_work_quantum", audit_secs is not None and audit_secs < 300,
              audit_step_seconds=audit_secs,
              interpretation=("~16s is far below the 2700s work-quantum signature; "
                              "no audit artifact was produced, so the mechanism is "
                              "inferred from public job metadata, not log lines")),
        check("audit_logs_http_403_unavailable", logs_status == 403,
              logs_http_status=logs_status,
              meaning="mechanism not log-quoted; classification hedged"),
        check("snapshot_commit_parent_is_prior_cycle",
              git("rev-parse", f"{SNAPSHOT_COMMIT}^")[1] == PRIOR_SNAPSHOT_COMMIT,
              parent=git("rev-parse", f"{SNAPSHOT_COMMIT}^")[1]),
        check("snapshot_write_scope_repro_clean", scope_rc == 0
              and scope_v.get("verdict") == "SCOPE_CLEAN" and scope_v.get("n_bad") == 0,
              exit_code=scope_rc, verdict=scope_v.get("verdict"),
              n_entries=scope_v.get("n_entries"), n_bad=scope_v.get("n_bad"),
              added=(scope.get("reconstruction") or {}).get("added_paths"),
              modified=(scope.get("reconstruction") or {}).get("modified_paths")),
        check("snapshot_files_present_and_pinned",
              sha256_file(SNAP_WRAPPER) == SNAP_WRAPPER_SHA
              and sha256_file(SNAP_ENGINE) == SNAP_ENGINE_SHA
              and sha256_file(SNAP_REPORT) == SNAP_REPORT_SHA,
              hashes={"wrapper": sha256_file(SNAP_WRAPPER),
                      "engine": sha256_file(SNAP_ENGINE),
                      "report": sha256_file(SNAP_REPORT)}),
        check("snapshot_wrapper_record_nonconformant",
              len(snap_w) == 34 and len(missing) == 17 and len(extra) == 3,
              n_keys=len(snap_w), n_missing=len(missing),
              missing=missing, extra=extra,
              failed_gates_type="list[str]",
              replay_verdict=replay_cmp.get("verdict")),
        check("snapshot_report_provenance_claim_unsupported_by_record",
              report_overclaim,
              report_states="full provenance layer restored, audit F5",
              record_has_frozen_hypothesis="frozen_hypothesis" in snap_w),
        check("snapshot_engine_record_conformant_and_measured",
              sha256_file(SNAP_ENGINE) == SNAP_ENGINE_SHA,
              verdict=load_json(SNAP_ENGINE).get("verdict"),
              n_gates=load_json(SNAP_ENGINE).get("n_gates"),
              n_keys=len(load_json(SNAP_ENGINE))),
        check("snapshot_root_state_advanced_to_run",
              snap_root.get("github_run") == int(RESUMED_RUN_ID)
              and snap_root.get("proposed_run_id") == int(RESUMED_RUN_ID)
              and len(snap_root_refs) == 442
              and all(r in snap_root_refs for r in snapshot_refs),
              github_run=snap_root.get("github_run"),
              evidence_refs_n=snap_root.get("evidence_refs_n"),
              len_refs=len(snap_root_refs),
              snapshot_refs_present=all(r in snap_root_refs for r in snapshot_refs)),
        check("snapshot_lane_state_stale_causes_parity_failure",
              snap_lane.get("github_run") == 50370939399
              and len(snap_lane_refs) == 346
              and not any(r in snap_lane_refs for r in snapshot_refs),
              lane_github_run=snap_lane.get("github_run"),
              lane_evidence_refs_n=snap_lane.get("evidence_refs_n"),
              lane_len_refs=len(snap_lane_refs),
              lane_has_snapshot_refs=any(r in snap_lane_refs for r in snapshot_refs)),
        check("pre_fix_state_gate_failed_only_root_lane_parity",
              pre_gate.get("verdict") == "AT_LEAST_ONE_CHECK_FAILED"
              and pre_gate.get("n_failed") == 1
              and pre_gate.get("failed_checks") == ["root_lane_parity@both"],
              verdict=pre_gate.get("verdict"),
              n_checks=pre_gate.get("n_checks"),
              n_failed=pre_gate.get("n_failed"),
              failed_checks=pre_gate.get("failed_checks")),
    ]
    n_failed = sum(1 for c in checks if not c["passed"])
    failure_summary = (
        f"Run {RESUMED_RUN_ID}'s producer team job succeeded end to end "
        "(Run lane cycle, state validation, junk clean, write-scope enforcement, "
        "snapshot persistence). Its independent-audit job failed at step 5 "
        f"'Independent audit' ({audit_step.get('started_at')} -> "
        f"{audit_step.get('completed_at')}, {audit_secs}s); steps 6-7 and "
        "integrate were skipped and no audit branch or gate exists, so the run "
        "issued no verdict. Job logs are HTTP 403 unauthenticated, so the exact "
        "audit-agent failure mechanism is UNDETERMINED; this is classified "
        "ORCHESTRATION_AUDIT_JOB_FAILURE_MECHANISM_UNDETERMINED, not a producer, "
        "product, write-scope or work-quantum failure. Independently, the "
        "persisted snapshot has two producer-side audit-readiness defects: (1) "
        "its wrapper record 53224933813.json is a 34-key lossy projection that "
        "violates the committed 48-key wrapper schema (17 needed fields absent, "
        "3 non-schema keys added, failed_gates changed from measured objects to "
        "bare strings) while the snapshot report claims 'full provenance layer "
        "restored, audit F5' - the committed valid engine record supplies the "
        "full provenance and reproduces on verification replay; (2) the snapshot "
        "updated root state/evaluation.json (github_run 53224933813, 442 refs) "
        "but left evaluation/state/evaluation.json stale (github_run 50370939399, "
        "346 refs), so state-integrity gate fails solely root_lane_parity@both."
    )
    out = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "diagnosed_run_id": RESUMED_RUN_ID,
        "generated_at_utc": now_utc(),
        "failure_class": "ORCHESTRATION_AUDIT_JOB_FAILURE_MECHANISM_UNDETERMINED",
        "secondary_findings": [
            "SNAPSHOT_WRAPPER_RECORD_SCHEMA_NONCONFORMANCE",
            "SNAPSHOT_REPORT_UNSUPPORTED_PROVENANCE_CLAIM",
            "SNAPSHOT_LANE_STATE_STALE_CAUSING_PARITY_FAILURE",
        ],
        "verdict": "DIAGNOSIS_CONFIRMED" if n_failed == 0 else "DIAGNOSIS_INCOMPLETE",
        "n_checks": len(checks),
        "n_failed": n_failed,
        "checks": checks,
        "failure_summary": failure_summary,
        "api": {
            "resumed_run": api_run.get("path"), "resumed_jobs": api_jobs.get("path"),
            "resumed_run_source": api_run.get("source"),
            "resumed_jobs_source": api_jobs.get("source"),
        },
        "step_durations_seconds": {
            "audit_independent_audit": audit_secs,
            "scope_repro_wall": scope_secs,
        },
        "audit_branch_probe": branch,
        "audit_logs_http_status": logs_status,
        "control_plane_hardening_items_recorded_not_edited": [
            ".github/** is control-plane scope and is not edited from this lane. "
            "The audit job's step 5 failure is visible only as exit code 1; logs "
            "return HTTP 403 unauthenticated, so causal mechanism attribution cannot "
            "be read from logs in this offline-capable producer image.",
            "The producer workflow does not run the lane's state-integrity gate "
            "before persisting the team snapshot; a stale lane-state mirror was "
            "therefore persisted. This resume repairs it append-only and records "
            "the control-plane observation without editing .github.",
        ],
    }
    write_json(OUT / f"diagnosis_{RESUMED_RUN_ID}.json", out)
    return out


def deliverable_stage(replay_cmp: dict, diag: dict) -> dict:
    snap_w = load_json(SNAP_WRAPPER)
    snap_e = load_json(SNAP_ENGINE)
    rep_w = load_json(REPLAY_DIR / f"{RUN_ID}.json")
    rep_e = load_json(REPLAY_DIR / f"{RUN_ID}_engine_mapping_free_recall_falsifier.json")
    missing = replay_cmp.get("missing_wrapper_fields") or []
    extra = replay_cmp.get("extra_snapshot_wrapper_fields") or []
    frozen_report_claim = (
        "full provenance layer restored, audit F5" in SNAP_REPORT.read_text(encoding="utf-8")
        and "frozen_hypothesis" not in snap_w
    )
    checks = [
        check("snapshot_commit_preserved_unchanged",
              sha256_file(SNAP_WRAPPER) == SNAP_WRAPPER_SHA
              and sha256_file(SNAP_ENGINE) == SNAP_ENGINE_SHA
              and sha256_file(SNAP_REPORT) == SNAP_REPORT_SHA,
              note="this resume never edits or deletes snapshot artifacts"),
        check("snapshot_engine_record_valid",
              snap_e.get("schema") == "lex-evaluation-mapping-free-recall-falsifier/1"
              and snap_e.get("verdict") == "PRODUCT_FALSIFIED"
              and snap_e.get("n_questions_measured") == 3
              and snap_e.get("n_gates") == 18
              and snap_e.get("n_passed") == 11
              and snap_e.get("n_failed") == 4
              and snap_e.get("n_reported") == 3
              and snap_e.get("input_drift") == []
              and snap_e.get("packets_measured") == ["39319405429"]
              and snap_e.get("product_mount_head") == "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f"
              and all(k in snap_e for k in ("frozen_hypothesis", "freeze_record",
                                             "rehash_before_execution", "rehash_after_execution",
                                             "input_drift_invalidates_run", "frozen_spec",
                                             "frozen_label_rubric", "analyst_mapping_not_consumed",
                                             "retraction_provenance")),
              verdict=snap_e.get("verdict"), n_gates=snap_e.get("n_gates"),
              counts={k: snap_e.get(k) for k in ("n_passed", "n_failed", "n_reported")}),
        check("snapshot_wrapper_record_is_lossy_projection",
              len(snap_w) == 34 and len(missing) == 17 and len(extra) == 3
              and all(isinstance(x, str) for x in (snap_w.get("failed_gates") or [])),
              n_keys=len(snap_w), missing=missing, extra=extra),
        check("snapshot_report_overclaims_record_provenance",
              frozen_report_claim,
              report_claim="full provenance layer restored, audit F5",
              record_has_frozen_hypothesis="frozen_hypothesis" in snap_w),
        check("verification_replay_reproduces_engine_record",
              replay_cmp.get("n_failed") == 0
              and replay_cmp.get("verdict", "").startswith("REPLAY_REPRODUCES_ENGINE_RECORD"),
              comparison="results/evaluation/operational_resume_53225440517/"
                         f"benchmark_replay_comparison_{RUN_ID}.json",
              verdict=replay_cmp.get("verdict")),
        check("replay_and_snapshot_engine_measurement_identical_modulo_env",
              {k: v for k, v in snap_e.items() if k not in ("run_id", "generated_at_utc", "numeric_environment")}
              == {k: v for k, v in rep_e.items() if k not in ("run_id", "generated_at_utc", "numeric_environment")}),
        check("frozen_inputs_unmoved",
              sha256_file(WRAPPER_SRC) == WRAPPER_SHA
              and sha256_file(ENGINE_SRC) == ENGINE_SHA
              and sha256_file(ENGINE_HYP) == ENGINE_HYP_SHA
              and sha256_file(ENGINE_FREEZE) == ENGINE_FREEZE_SHA
              and sha256_file(RULES_LABEL) == RULES_LABEL_SHA
              and sha256_file(RULES_GEOMETRY) == RULES_GEOMETRY_SHA
              and sha256_file(RETRIEVAL_SPEC) == RETRIEVAL_SPEC_SHA),
        check("no_audit_gate_or_branch_for_snapshot",
              not (REPO / f"results/audit/evaluation/CYCLE_{RESUMED_RUN_ID}_GATE.json").is_file()
              and diag.get("audit_branch_probe", {}).get("exists") is False,
              meaning="snapshot remains PENDING_INDEPENDENT_AUDIT; no verdict of record exists"),
        check("diagnosis_confirmed", diag.get("verdict") == "DIAGNOSIS_CONFIRMED",
              verdict=diag.get("verdict"), n_checks=diag.get("n_checks"),
              n_failed=diag.get("n_failed")),
        check("standing_falsification_record_of_record_unchanged",
              sha256_file(ENGINE_FREEZE) == ENGINE_FREEZE_SHA
              and sha256_file(ENGINE_SRC) == ENGINE_SHA
              and snap_e.get("verdict") == "PRODUCT_FALSIFIED",
              note=("snapshot engine record remains PRODUCT_FALSIFIED on packet "
                    "39319405429; no frozen bar or rubric touched")),
    ]
    n_failed = sum(1 for c in checks if not c["passed"])
    out = {
        "schema": "lex-evaluation-operational-resume-deliverable-verification/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED_RUN_ID,
        "generated_at_utc": now_utc(),
        "snapshot_commit": SNAPSHOT_COMMIT,
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": n_failed,
        "verdict": ("DELIVERABLE_VERIFIED_AND_SNAPSHOT_AUDIT_READY"
                    if n_failed == 0 else "DELIVERABLE_VERIFICATION_INCOMPLETE"),
        "claim_ceiling": ("Verification of the persisted snapshot deliverable and "
                          "append-only correction-of-record; not a new measurement, "
                          "bar movement, admission or serve verdict."),
    }
    write_json(OUT / f"deliverable_verification_{RUN_ID}.json", out)

    correction = {
        "schema": "lex-evaluation-correction-of-record/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "corrected_run_id": RESUMED_RUN_ID,
        "generated_at_utc": now_utc(),
        "snapshot_commit": SNAPSHOT_COMMIT,
        "preserved_artifacts": [
            {"path": str(SNAP_WRAPPER.relative_to(REPO)), "sha256": SNAP_WRAPPER_SHA},
            {"path": str(SNAP_ENGINE.relative_to(REPO)), "sha256": SNAP_ENGINE_SHA},
            {"path": str(SNAP_REPORT.relative_to(REPO)), "sha256": SNAP_REPORT_SHA},
        ],
        "findings": [
            {
                "id": "C1_WRAPPER_RECORD_NONCONFORMANT",
                "severity": "audit_readiness_defect",
                "what": ("Committed 53224933813.json has 34 keys, not the 48-key "
                         "lex-evaluation-minimal-ca-falsify-benchmark/1 contract, "
                         "and changes failed_gates from measured objects to bare "
                         "strings."),
                "evidence": {"missing_fields": missing, "extra_fields": extra,
                             "n_gates_correctly_present": 18,
                             "measurement_values_agree": True},
                "correction": ("The valid committed engine record "
                               "53224933813_engine_mapping_free_recall_falsifier.json "
                               "is the full-provenance measurement of record for "
                               "this snapshot; a post-freeze verification replay "
                               "reproduces every engine measurement/provenance field "
                               "except run_id, generated_at_utc and numeric_environment."),
            },
            {
                "id": "C2_REPORT_PROVENANCE_CLAIM_UNSUPPORTED",
                "severity": "report_only_overclaim",
                "what": ("reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md "
                         "states 'full provenance layer restored, audit F5' and "
                         "prints a frozen-hypothesis sha, but the committed wrapper "
                         "record it names as its machine record contains no "
                         "frozen_hypothesis, freeze_record, rehash maps or "
                         "wrapper_instrument fields."),
                "evidence": {"report_path": str(SNAP_REPORT.relative_to(REPO)),
                             "report_sha256": SNAP_REPORT_SHA,
                             "record_has_frozen_hypothesis": "frozen_hypothesis" in snap_w},
                "correction": ("Claim is superseded for audit purposes by this "
                               "correction-of-record and the verified engine record; "
                               "the historical report is preserved unmodified."),
            },
            {
                "id": "C3_LANE_STATE_STALE_PARITY_FAILURE",
                "severity": "state_hygiene_defect",
                "what": ("Root state/evaluation.json advanced to github_run "
                         "53224933813 with 442 refs; evaluation/state/evaluation.json "
                         "remained at 50370939399 with 346 refs; state-integrity gate "
                         "failed solely root_lane_parity@both."),
                "correction": ("evaluation/state_update_53225440517.py syncs both "
                               "state files additively to github_run 53225440517, "
                               "appends new refs to both, preserves accepted_run_id "
                               "40258497460 and direction_version 68, and leaves "
                               "audit pending."),
            },
        ],
        "correction_note_report": "reports/evaluation/CORRECTION_OF_RECORD_53224933813.md",
        "measurement_unchanged": {
            "verdict": snap_e.get("verdict"),
            "n_questions_measured": snap_e.get("n_questions_measured"),
            "n_gates": snap_e.get("n_gates"),
            "n_passed": snap_e.get("n_passed"),
            "n_failed": snap_e.get("n_failed"),
            "n_reported": snap_e.get("n_reported"),
            "packet": snap_e.get("packets_measured"),
            "product_mount_head": snap_e.get("product_mount_head"),
        },
        "claim_ceiling": ("Append-only correction of provenance/schema and state "
                          "hygiene only; no measurement is changed, no bar moved, "
                          "no packet admitted, no serve verdict issued."),
    }
    write_json(OUT / f"correction_of_record_{RESUMED_RUN_ID}.json", correction)
    return out


def item2_stage() -> dict:
    prior = load_json(PRIOR_GATE)
    product = load_json(MOUNT / "state/product.json")
    p = subprocess.run(["git", "-C", str(MOUNT), "rev-parse", "HEAD"],
                       capture_output=True, text=True, timeout=30)
    head = p.stdout.strip() if p.returncode == 0 else None
    markers_path = MOUNT / "product/query/counter_evidence_span.py"
    marker_text = markers_path.read_text(encoding="utf-8") if markers_path.is_file() else ""
    tokens = ["_content_rejection_sweep", "n_incumbent_downgraded",
              "REJECTION/INCUMBENT", "Content quality filter"]
    marker_lines = {t: [i for i, line in enumerate(marker_text.splitlines(), 1) if t in line]
                    for t in tokens}
    p1 = bool(all(marker_lines[t] for t in tokens)
              and (product.get("v68_delivery") or {}).get("status") == "LANDED")

    # Frozen family roles from accepted instrument (hash-verified import).
    if sha256_file(ACCEPTED_FAMILY_SRC) != ACCEPTED_FAMILY_SHA:
        raise SystemExit("environment error: accepted family instrument sha mismatch")
    spec = importlib.util.spec_from_file_location("_accepted_family_53225440517", ACCEPTED_FAMILY_SRC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def role_of(rel: str) -> str:
        parts = rel.split("/")
        if "server_slice" in parts:
            return "server/served"
        return "offline/" + parts[-1].split(".bundle.json")[0]

    frozen_roles: dict[str, int] = {}
    for _fam, rels in mod.PROBE_BUNDLES.items():
        for rel in rels:
            r = role_of(rel)
            frozen_roles[r] = frozen_roles.get(r, 0) + 1
    r = role_of(mod.PRIOR_CYCLE_CONTROL)
    frozen_roles[r] = frozen_roles.get(r, 0) + 1

    # Current post-repair inventory (same filter as accepted precondition gate).
    post_roles: dict[str, int] = {}
    post_n = 0
    for slice_dir in ("offline_slice", "server_slice"):
        base = MOUNT / "results/product" / slice_dir
        if not base.is_dir():
            continue
        for bundle in sorted(base.glob("*/*.bundle.json")):
            try:
                doc = load_json(bundle)
            except Exception:
                continue
            ces = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
            if "content_filter" not in ces:
                continue
            rank = f"results/product/{slice_dir}/{bundle.parent.name}/{bundle.name}"
            rr = role_of(rank)
            post_roles[rr] = post_roles.get(rr, 0) + 1
            post_n += 1
    roles = sorted(set(frozen_roles) | set(post_roles))
    per_role = {}
    deficits = {}
    superset = True
    for role in roles:
        need = int(frozen_roles.get(role, 0))
        have = int(post_roles.get(role, 0))
        ok = have >= need
        superset = superset and ok
        per_role[role] = {"frozen": need, "post_repair": have,
                          "satisfied": ok, "deficit": max(0, need - have)}
        if not ok:
            deficits[role] = max(0, need - have)
    p2 = superset

    # Packet-of-record scored-candidate count (frozen scored statuses).
    rules = load_json(RULES_LABEL)
    scored = {str(s).strip().lower()
              for s in ((rules.get("rubric") or {}).get("scored_statuses") or [])}
    packet_total = 0
    packet_bundles = []
    base = MOUNT / "results/product/gate_packet/39319405429/questions"
    for b in sorted(base.glob("*.bundle.json")):
        doc = load_json(b)
        rows = doc.get("decisions") or []
        cand = [row for row in rows
                if str(row.get("counter_status") or "").strip().lower() in scored]
        verified = [row for row in cand if row.get("counter_evidence_verified") is True]
        packet_total += len(cand)
        packet_bundles.append({"bundle": b.name, "n_decisions": len(rows),
                               "n_scored_counter_candidates": len(cand),
                               "n_counter_evidence_verified_scored": len(verified)})
    p3 = packet_total >= 1
    execute = bool(p1 and p2 and p3)
    checks = [
        check("current_mount_available", head is not None, head=head),
        check("p1_rejection_incumbent_leg_landed", p1,
              all_markers_found=all(marker_lines[t] for t in tokens),
              v68_delivery_status=(product.get("v68_delivery") or {}).get("status")),
        check("p2_full_flagship_family_not_regenerated", p2 is False,
              per_role=per_role, deficit_roles=deficits,
              frozen_total=sum(frozen_roles.values()), post_repair_total=post_n),
        check("p3_packet_of_record_vacuous", p3 is False,
              scored_statuses=sorted(scored), bundles=packet_bundles,
              n_scored_counter_candidates_total=packet_total),
        check("decision_rule_not_yet_discriminating", execute is False,
              execute_item2_condition=execute),
    ]
    n_failed = sum(1 for c in checks if not c["passed"])
    out = {
        "schema": "lex-evaluation-operational-resume-item2-check/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "generated_at_utc": now_utc(),
        "mount": str(MOUNT),
        "mount_head": head,
        "mount_state_product_json_sha256": sha256_file(MOUNT / "state/product.json"),
        "prior_precondition_gate": {
            "path": str(PRIOR_GATE.relative_to(REPO)),
            "run_id": prior.get("run_id"),
            "verdict": prior.get("verdict"),
            "mount_head": prior.get("product_mount_head"),
        },
        "P1_rejection_incumbent_leg_landed": p1,
        "P2_full_flagship_family_regenerated": p2,
        "P3_packet_of_record_non_vacuous": p3,
        "execute_item2": execute,
        "status": "EXECUTE_ITEM2" if execute else "NOT_YET_DISCRIMINATING",
        "leg_markers": marker_lines,
        "frozen_family_roles": frozen_roles,
        "post_repair_inventory": {"n_bundles": post_n, "roles": post_roles},
        "set_relation_per_role": per_role,
        "deficit_roles": deficits,
        "packet_of_record": {"n_scored_counter_candidates_total": packet_total,
                             "bundles": packet_bundles,
                             "verdict": "NON_VACUOUS" if p3 else "VACUOUS_NO_COUNTER_CANDIDATES"},
        "checks": checks,
        "n_checks": len(checks),
        "n_failed": n_failed,
        "no_standing_falsification_rerun_by_this_check": True,
        "no_scoring_or_classification": True,
        "no_174k_benchmark": True,
        "network_calls": 0,
        "claim_ceiling": ("Read-only deterministic set-relation check of the v68 "
                          "item-(2) preconditions on current mounted bytes; not a "
                          "content measurement, not a re-measure, not a bar, not a "
                          "serve verdict. Verdict remains NOT_YET_DISCRIMINATING."),
    }
    write_json(OUT / f"item2_precondition_check_{RUN_ID}.json", out)
    return out


def main() -> int:
    freeze = verify_freeze()
    write_json(OUT / f"freeze_check_{RUN_ID}.json", freeze)
    if not freeze["ok"]:
        print(json.dumps({"verdict": "FREEZE_INTEGRITY_FAILURE",
                          "failed": [c for c in freeze["checks"] if not c["passed"]]},
                         indent=2))
        return 2

    api_run = capture_api("run", RESUMED_RUN_ID)
    api_jobs = capture_api("jobs", RESUMED_RUN_ID)
    api_run_cur = capture_api("run", RUN_ID)
    api_jobs_cur = capture_api("jobs", RUN_ID)
    write_json(OUT / "api_capture_summary.json", {
        "run_id": RUN_ID, "captured_at_utc": now_utc(),
        "resumed_run": {k: api_run.get(k) for k in ("path", "source", "network", "url")},
        "resumed_jobs": {k: api_jobs.get(k) for k in ("path", "source", "network", "url")},
        "current_run": {k: api_run_cur.get(k) for k in ("path", "source", "network", "url")},
        "current_jobs": {k: api_jobs_cur.get(k) for k in ("path", "source", "network", "url")},
    })

    replay = replay_stage()
    replay_cmp = compare_records(replay)
    diag = diagnosis_stage(api_run, api_jobs, replay_cmp)
    deliv = deliverable_stage(replay_cmp, diag)
    item2 = item2_stage()

    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED_RUN_ID,
        "generated_at_utc": now_utc(),
        "direction_version": DIRECTION_VERSION,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "verdicts": {
            "freeze_integrity": "PASS" if freeze["ok"] else "FAIL",
            "diagnosis": diag["verdict"],
            "diagnosis_failure_class": diag["failure_class"],
            "replay_comparison": replay_cmp["verdict"],
            "deliverable_verification": deliv["verdict"],
            "item2_status": item2["status"],
        },
        "standing_falsification": {
            "verdict": "PRODUCT_FALSIFIED",
            "packet": "39319405429",
            "n_gates": 18, "n_passed": 11, "n_failed": 4, "n_reported": 3,
            "unchanged": True,
        },
        "state_posture": {
            "accepted_run_id": ACCEPTED_RUN_ID,
            "direction_version": DIRECTION_VERSION,
            "audit_status": "PENDING_INDEPENDENT_AUDIT",
            "accepted_as_evidence": False,
            "continue_recommended": False,
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "no_new_same_question_cycle": True,
        "no_bar_movement": True,
        "no_frozen_edit": True,
        "no_174k_benchmark": True,
        "no_serve_verdict": True,
        "claim_ceiling": ("Operational-resume diagnosis, verification replay of "
                          "already-committed bytes, and append-only correction/state "
                          "hygiene only."),
    }
    write_json(OUT / f"summary_{RUN_ID}.json", summary)
    print(json.dumps(summary, indent=2))
    return 0 if all([
        diag.get("n_failed") == 0,
        replay_cmp.get("n_failed") == 0,
        deliv.get("n_failed") == 0,
        item2.get("n_failed") == 0,
    ]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
