#!/usr/bin/env python3
"""Operational resume of failed evaluation run 48799200550 (resume run 48800155537).

WHAT THIS IS
------------
Run 48799200550 failed at its ``Run lane cycle`` step and its persisted team
snapshot points at the SAME commit as the resume base (no committed delta).
This instrument does the two things the resume directive names:

1. DIAGNOSE the orchestration/validation failure from the committed GitHub
   job record (``results/evaluation/orchestration/48800155537_prior_run_48799200550_raw.json``).
   It deliberately records the unresolvable part (the wrapper child exit code)
   as UNRESOLVED instead of inventing a cause.

2. VERIFY the latest complete-but-never-audited evaluation producer cycle
   (48782612654, commit ad1106d82) by REPLAYING the committed 24-cell cache and
   comparing the reproduced counts against that cycle's pinned result. The
   verification is offline (``network_calls=0``) and read-only over the frozen
   v49 benchmark: it does not re-freeze, edit or re-run it live.

It also adjudicates the open recommendation from 48782612654 -- "re-freeze with
a per-language counter gate and explicit language scope" -- by testing whether
such a gate is constructible from this population's ground truth at all.

REUSE-FIRST
-----------
* ``evaluation.retrieval_gate.frozen``      frozen spec, digest pin, matcher
* ``evaluation.retrieval_gate.gates``       row extraction, authority matching
* ``evaluation.retrieval_gate.run_retrieval_benchmark``
                                           ``build_query_plan`` / offline ``run_pass``

No threshold, predicate, tokeniser table, stoplist or verdict contract is
defined outside the frozen hypothesis
(``evaluation/OPERATIONAL_RESUME_48800155537_HYPOTHESIS_V1.json``), which was
written and committed before this execution.

Exit codes:
  0  MEASURED (all controls hold; reproduction plus testability adjudication)
  2  NOT_MEASURED_VACUOUS (pin/cache/control failure)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.retrieval_gate import run_retrieval_benchmark as runner  # noqa: E402

SCHEMA = "lex-evaluation-operational-resume-verification/1"
HYPOTHESIS_RELPATH = "evaluation/OPERATIONAL_RESUME_48800155537_HYPOTHESIS_V1.json"
RAW_JOBS_RELPATH = (
    "results/evaluation/orchestration/48800155537_prior_run_48799200550_raw.json")
DIAGNOSIS_RELPATH = (
    "results/evaluation/orchestration/48800155537_prior_run_48799200550_diagnosis.json")
OUT_RELPATH = "results/evaluation/operational_resume_48800155537/verification.json"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"

EXIT_MEASURED = 0
EXIT_VACUOUS = 2


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_json(payload: object) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _present(known: list[str], rows: list[dict]) -> list[str]:
    matched = gates.match_authorities(known, rows)
    return sorted(a for a, core in matched.items() if core)


def _seconds(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds()


def diagnose_prior_run(raw: dict) -> dict:
    """Facts only, read from the committed REST capture; no inferred rc."""
    jobs = (raw.get("jobs") or {}).get("jobs") or []
    run = raw.get("run") or {}
    by_name = {j.get("name"): j for j in jobs}

    def job_view(name: str) -> dict:
        j = by_name.get(name) or {}
        steps = []
        for s in j.get("steps") or []:
            steps.append({
                "number": s.get("number"),
                "name": s.get("name"),
                "conclusion": s.get("conclusion"),
                "started_at": s.get("started_at"),
                "completed_at": s.get("completed_at"),
                "seconds": _seconds(s.get("started_at"), s.get("completed_at")),
            })
        return {
            "name": name,
            "conclusion": j.get("conclusion"),
            "started_at": j.get("started_at"),
            "completed_at": j.get("completed_at"),
            "seconds": _seconds(j.get("started_at"), j.get("completed_at")),
            "steps": steps,
        }

    team = job_view("team")
    audit = job_view("audit")
    integrate = job_view("integrate")
    step6 = next((s for s in team["steps"] if s.get("name") == "Run lane cycle"), None)
    persist = next((s for s in team["steps"] if s.get("name") == "Persist team snapshot"), None)
    validate = next(
        (s for s in team["steps"] if s.get("name") == "Validate active MVP producer state"),
        None)
    scope = next(
        (s for s in team["steps"] if s.get("name") == "Enforce lane write scope"), None)
    refs = raw.get("refs_observed") or {}
    no_delta = (
        refs.get("cycle_team") == refs.get("lab_evaluation")
        and refs.get("audit_ref_present") is False)
    diagnosis = {
        "prior_run": run.get("id"),
        "prior_run_name": run.get("name"),
        "prior_run_head_sha": run.get("head_sha"),
        "prior_run_conclusion": run.get("conclusion"),
        "team_job": team,
        "audit_job": audit,
        "integrate_job": integrate,
        "failed_step": step6,
        "persist_step": persist,
        "validate_step": validate,
        "scope_step": scope,
        "refs_observed": refs,
        "no_committed_delta": no_delta,
        "audit_gate_produced": audit.get("conclusion") not in (None, "skipped"),
        "logs_available": False,
        "logs_note": raw.get("capture_note"),
        "root_cause_class": (
            "AGENT_STEP_FAILURE_BEFORE_DURABLE_WRITE"
            if (team.get("conclusion") == "failure" and no_delta
                and step6 and step6.get("conclusion") == "failure")
            else "UNCLASSIFIED"),
        "wrapper_child_exit_code": "UNRESOLVED",
        "wrapper_child_exit_code_reason": (
            "GitHub job-logs endpoint requires admin; 403 recorded. The wrapper "
            "maps rc 67/78/75/76 and model-auth failures, so a cause is NOT "
            "asserted from the failed step name alone."),
        "valid_work_lost": False,
        "valid_work_note": (
            "The persisted team branch equals the resume base and lab/evaluation; "
            "no producer commit or audit gate exists for 48799200550, so the "
            "failure destroyed no committed evaluation work."),
        "resume_action": "OPERATIONAL_RESUME_ON_PERSISTED_SNAPSHOT",
    }
    return diagnosis


def reproduce_population(spec: dict, queries: list[dict]) -> dict:
    langs = frozen.LANGUAGES
    per_question = []
    union_pass = 0
    language_valid_counter = 0
    per_lang_testable = {lang: 0 for lang in langs}
    per_lang_present = {lang: 0 for lang in langs}
    per_id = {}

    for q in spec["questions"]:
        slug = q["slug"]
        known = [c["id"] for c in q.get("known_counter_ids") or []]
        union_hits = _present(known, gates._pool(queries, slug=slug))
        union_ok = bool(union_hits)
        union_pass += int(union_ok)

        counter_by_lang = {}
        for lang in langs:
            rows = gates._pool(queries, slug=slug, channel="counter", language=lang)
            hits = _present(known, rows)
            counter_by_lang[lang] = {
                "n_rows": len(rows),
                "present": hits,
                "n_present": len(hits),
                "testable": bool(hits),
            }
            per_lang_testable[lang] += int(bool(hits))
            per_lang_present[lang] += len(hits)

        lang_valid = all(counter_by_lang[lang]["present"] for lang in langs)
        language_valid_counter += int(lang_valid)

        for aid in known:
            langs_present = {
                lang: aid in counter_by_lang[lang]["present"] for lang in langs}
            per_id[aid] = langs_present

        per_question.append({
            "slug": slug,
            "n_required_counter_ids": len(known),
            "counter_channel_by_language": counter_by_lang,
            "frozen_union_gate_pass": union_ok,
            "union_hits": union_hits,
            "language_valid_counter_channel": lang_valid,
        })

    coverage = {
        aid: {**langs_present,
              "n_languages": sum(1 for v in langs_present.values() if v)}
        for aid, langs_present in per_id.items()
    }
    return {
        "per_question": per_question,
        "aggregate": {
            "n_questions": len(per_question),
            "union_counter_gate_passed_questions": union_pass,
            "n_questions_language_valid_counter_channel": language_valid_counter,
            "per_language_counter_testable_questions": per_lang_testable,
            "per_language_counter_present_total": per_lang_present,
            "n_known_counter_ids_total": len(coverage),
            "n_known_counter_ids_present_in_zero_languages": sum(
                1 for c in coverage.values() if c["n_languages"] == 0),
            "n_known_counter_ids_present_in_all_three_languages": sum(
                1 for c in coverage.values() if c["n_languages"] == 3),
            "per_id_counter_channel_language_coverage": coverage,
        },
    }


def _ground_truth_has_language_dimension(spec: dict) -> dict:
    """Does any known_counter_id carry a decision-language field?"""
    questions = {}
    for q in spec["questions"]:
        ids = q.get("known_counter_ids") or []
        keys = sorted({k for c in ids for k in c})
        questions[q["slug"]] = {
            "n_ids": len(ids),
            "fields_observed": keys,
            "has_explicit_language_field": any(
                ("lang" in k.lower()) for k in keys),
        }
    return {
        "per_question": questions,
        "any_question_has_language_field": any(
            v["has_explicit_language_field"] for v in questions.values()),
    }


def build_result(run_id: str) -> dict:
    hyp_path = REPO_ROOT / HYPOTHESIS_RELPATH
    hyp = load_json(hyp_path)
    spec = frozen.load_frozen()
    pins_before = {
        "hypothesis_sha256": sha256_file(hyp_path),
        "frozen_spec_sha256": sha256_file(frozen._PATH),
        "offline_verify_sha256": sha256_file(
            REPO_ROOT / hyp["frozen_inputs"]["offline_verify_relpath"]),
        "raw_jobs_sha256": sha256_file(REPO_ROOT / RAW_JOBS_RELPATH),
    }

    cache_dir = REPO_ROOT / CACHE_RELDIR
    plan = runner.build_query_plan(spec)
    queries, _wall = runner.run_pass(plan, spec, offline=True, cache_dir=cache_dir)

    offline = load_json(REPO_ROOT / hyp["frozen_inputs"]["offline_verify_relpath"])
    off_by_key = {q["query_key"]: q for q in offline.get("queries") or []}
    cache_rows = []
    for q in queries:
        acc = off_by_key.get(q["query_key"]) or {}
        cache_rows.append({
            "query_key": q.get("query_key"),
            "status": q.get("status"),
            "from_cache": bool(q.get("from_cache")),
            "raw_sha256": q.get("raw_sha256"),
            "ids_sha256": q.get("ids_sha256"),
            "matches_offline_verify": (
                q.get("status") == 200 and bool(q.get("from_cache"))
                and q.get("raw_sha256") == acc.get("raw_sha256")
                and q.get("ids_sha256") == acc.get("ids_sha256")),
        })

    repro = reproduce_population(spec, queries)
    agg = repro["aggregate"]
    expected = hyp["expected_reproduction"]
    repro_ok = all(
        agg[key] == expected[key]
        for key in (
            "union_counter_gate_passed_questions",
            "n_questions",
            "per_language_counter_testable_questions",
            "per_language_counter_present_total",
            "n_known_counter_ids_total",
            "n_known_counter_ids_present_in_zero_languages",
            "n_known_counter_ids_present_in_all_three_languages",
            "n_questions_language_valid_counter_channel",
        ))

    # Determinism: a second offline replay must be byte/ids identical.
    queries2, _wall2 = runner.run_pass(plan, spec, offline=True, cache_dir=cache_dir)
    determinism = (
        [q.get("raw_sha256") for q in queries]
        == [q.get("raw_sha256") for q in queries2]
        and [q.get("ids_sha256") for q in queries]
        == [q.get("ids_sha256") for q in queries2])

    raw = load_json(REPO_ROOT / RAW_JOBS_RELPATH)
    diagnosis = diagnose_prior_run(raw)
    diag_exp = hyp["orchestration_diagnosis_expectations"]
    team = diagnosis["team_job"]
    step6 = diagnosis["failed_step"] or {}
    diag_ok = (
        diagnosis["prior_run"] == diag_exp["prior_run"]
        and diagnosis["prior_run_head_sha"] == diag_exp["prior_run_head_sha"]
        and team.get("conclusion") == diag_exp["team_job_conclusion"]
        and (step6.get("name") == diag_exp["failed_step"])
        and (step6.get("conclusion") == "failure")
        and (step6.get("seconds") or 0) >= diag_exp["failed_step_seconds_min"]
        and (diagnosis["persist_step"] or {}).get("conclusion")
        == diag_exp["persist_step_conclusion"]
        and diagnosis["audit_job"].get("conclusion")
        == diag_exp["audit_job_conclusion"]
        and diagnosis["integrate_job"].get("conclusion")
        == diag_exp["integrate_job_conclusion"]
        and diagnosis["no_committed_delta"] is True
        and diagnosis["root_cause_class"] == diag_exp["expected_diagnosis"])

    gt_lang = _ground_truth_has_language_dimension(spec)
    n_zero = agg["n_known_counter_ids_present_in_zero_languages"]
    n_all3 = agg["n_known_counter_ids_present_in_all_three_languages"]
    n_total = agg["n_known_counter_ids_total"]
    min_testable = min(agg["per_language_counter_testable_questions"].values())
    n_questions = agg["n_questions"]

    H1 = (
        not gt_lang["any_question_has_language_field"]
        and all(
            "counter::known_counter_recall::" in str(
                gates.known_counter_recall(q, queries).get("gate") or "")
            for q in spec["questions"]))
    H2 = (
        agg["union_counter_gate_passed_questions"] == n_questions
        and agg["n_questions_language_valid_counter_channel"] < n_questions)
    H3 = (
        not gt_lang["any_question_has_language_field"]
        and n_all3 == 0
        and n_zero > 0
        and min_testable < len(frozen.LANGUAGES)
        and n_total > 0)

    controls = {
        "C1_frozen_spec_sha_pinned": (
            pins_before["frozen_spec_sha256"]
            == hyp["frozen_inputs"]["frozen_spec_sha256"]),
        "C2_cache_replays_offline_verify_bytes_24_of_24": (
            len(cache_rows) == hyp["frozen_inputs"]["n_cells"]
            and all(r["matches_offline_verify"] for r in cache_rows)),
        "C3_population_non_vacuous": n_total > 0 and n_zero < n_total,
        "C4_union_gate_reproduced": (
            agg["union_counter_gate_passed_questions"] == n_questions),
        "C5_per_language_reproduction_matches_pinned_prior_values": repro_ok,
        "C6_determinism_two_replays_identical": determinism,
        "C7_pins_unchanged_after_execution": (
            sha256_file(hyp_path) == pins_before["hypothesis_sha256"]
            and sha256_file(frozen._PATH) == pins_before["frozen_spec_sha256"]
            and sha256_file(REPO_ROOT / hyp["frozen_inputs"]["offline_verify_relpath"])
            == pins_before["offline_verify_sha256"]),
        "C8_offline_only_no_network": all(r["from_cache"] for r in cache_rows),
        "C9_orchestration_diagnosis_matches_raw_jobs": diag_ok,
    }
    controls_all_hold = all(controls.values())

    if not controls_all_hold:
        verdict = "NOT_MEASURED_VACUOUS"
        falsification_proven = False
    elif H1 and H2 and H3:
        verdict = "PRIOR_FINDING_REPRODUCED_PER_LANGUAGE_GATE_NOT_CONSTRUCTIBLE"
        falsification_proven = True
    elif not H2:
        verdict = "PRIOR_FINDING_DIVERGED"
        falsification_proven = False
    else:
        verdict = "INCONCLUSIVE"
        falsification_proven = False

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": str(run_id),
        "direction_version": 68,
        "github_run": str(run_id),
        "operational_resume_of": 48799200550,
        "generated_at_utc": utc_now(),
        "hypothesis_relpath": HYPOTHESIS_RELPATH,
        "hypothesis_sha256": pins_before["hypothesis_sha256"],
        "prior_record": hyp["prior_record"],
        "pins_before_execution": pins_before,
        "cache_replay": cache_rows,
        "orchestration_diagnosis": diagnosis,
        "ground_truth_language_dimension": gt_lang,
        "reproduction": repro,
        "hypotheses": {
            "H1_union_counter_gate_is_language_blind": H1,
            "H2_union_gate_false_green": H2,
            "H3_per_language_gate_not_constructible": H3,
        },
        "controls": controls,
        "controls_all_hold": controls_all_hold,
        "result_verdict": verdict,
        "falsification_proven": falsification_proven,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "no_frozen_edits": True,
        "no_universal_174k_benchmarks": True,
        "claim_ceiling": hyp["claim_ceiling"],
        "pre_freeze_disclosure": hyp["pre_freeze_disclosure"],
        "snapshot_audit_ready": controls_all_hold and H1 and H2 and H3,
    }


def _emit(out: Path, record: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="48800155537")
    ap.add_argument("--out", default=str(REPO_ROOT / OUT_RELPATH))
    args = ap.parse_args(argv)
    record = build_result(args.run_id)
    _emit(Path(args.out), record)
    _emit(REPO_ROOT / DIAGNOSIS_RELPATH, record["orchestration_diagnosis"])
    return EXIT_MEASURED if record["controls_all_hold"] else EXIT_VACUOUS


if __name__ == "__main__":
    raise SystemExit(main())
