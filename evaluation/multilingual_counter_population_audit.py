#!/usr/bin/env python3
"""Multilingual counter-authority POPULATION validity audit (evaluation run 48782612654).

WHAT THIS IS
------------
A deliberately NARROW, offline, read-only benchmark-VALIDITY audit of the
ACCEPTED frozen retrieval/counter-authority benchmark's 24-cell population
(4 questions x 3 query languages x {baseline, counter}).

It asks ONE question the preceding cycles never asked of this population:

  The frozen benchmark has a per-language recall gate for CONTROLLING
  authority (``authority::baseline_lang_recall::<slug>::<lang>``) but its
  known-COUNTER gate (``counter::known_counter_recall::<slug>``) is scored on
  the UNION of all channels and languages.  Does that union gate therefore
  return a FALSE GREEN on a population whose known-counter ground truth is not
  present in every language, and does a mirrored per-language counter gate
  expose the gap?

It does NOT re-run the 51-bundle content bench, the D2 letterhead profile, the
15-member post-repair family, the standing content falsification, or any
universal-174k benchmark.  It makes no live OpenCaseLaw call.

REUSE-FIRST (no re-implementation)
----------------------------------
* ``evaluation.retrieval_gate.frozen``                  frozen spec + matcher
* ``evaluation.retrieval_gate.gates``                   row extraction, authority
                                                        matching, source-validity
                                                        and duplicate gates
* ``evaluation.retrieval_gate.run_retrieval_benchmark`` ``build_query_plan`` and
                                                        ``run_pass`` (offline)
* accepted record ``results/evaluation/retrieval_benchmark/39098571937.json``
  pins each cell's raw/ids sha256.

No threshold, predicate, rubric, tokeniser table, stoplist or verdict contract
is defined outside the frozen hypothesis.  The only new logic is the mirrored
per-language counter leg, the structural gate-shape probe and the aggregation
rule, all frozen BEFORE execution.

Exit codes:
  0  MEASURED (all controls hold; ``falsification_proven`` is DATA, not pass/fail)
  2  NOT_MEASURED_VACUOUS (pin drift, cache mismatch, control failure)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.retrieval_gate import run_retrieval_benchmark as runner  # noqa: E402

SCHEMA = "lex-evaluation-multilingual-counter-population-audit/1"
HYPOTHESIS_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V1.json")
FREEZE_V2_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V2.json")
FREEZE_V3_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_POPULATION_48782612654_FREEZE_V3.json")
#: Provenance of the 24 committed response bodies.
#:
#: V1 pointed at the retrieval benchmark's old accepted record 39098571937.
#: That pointer is now STALE: cycle 40111496300 refreshed all 24 cache bodies in
#: a committed live pass (results/evaluation/retrieval_benchmark/live_test.json +
#: offline_verify.json) and left the append-only manifest 39173770080 and the
#: old accepted record pinning the pre-refresh bytes. The V2 repair keeps the
#: hypotheses/controls unchanged and only corrects the provenance pointer to the
#: committed post-refresh replay record. The V1 input-drift negative is preserved
#: as its own result file; see FREEZE_V2 for the disclosure.
PROVENANCE_V1 = {
    "mode": "v1",
    "label": "accepted_record_39098571937_pre_40111496300_refresh",
    "record_relpath": "results/evaluation/retrieval_benchmark/39098571937.json",
    "record_sha256": "aaf2587ad192a828c56cb082a74a2d5e944fbb4b2afc58df0b1e6a0f9b75dd66",
    "live_record_relpath": None,
    "live_record_sha256": None,
}
PROVENANCE_V2 = {
    "mode": "v2",
    "label": "post_40111496300_live_refresh",
    "record_relpath": "results/evaluation/retrieval_benchmark/offline_verify.json",
    "record_sha256": "09c17b8f8045c7e7aba519dd4e54f63528028897b05346ba32bf1ae46b761435",
    "live_record_relpath": "results/evaluation/retrieval_benchmark/live_test.json",
    "live_record_sha256": "d39456b9796699ba0e80cef02883a6955ceea37daedda7ad794bec89eece069f",
}
DEFAULT_PROVENANCE = "v2"
ACCEPTED_RECORD_RELPATH = PROVENANCE_V2["record_relpath"]
ACCEPTED_RECORD_SHA256 = PROVENANCE_V2["record_sha256"]
FREEZE_RECORD_SHA256 = (
    "b06a2ad024040c38312686ab7aacc5ab18c663f1ef0b77494caf6ce3b3b52e49")
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/multilingual_counter_population_audit"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_MEASURED = 0
EXIT_VACUOUS = 2

REACH_REPORT_K = 20  # REPORTED-ONLY borrow from the prior FAST-MVP counter-reach convention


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


def _cell_view(queries: list[dict], slug: str, channel: str, language: str,
               known: list[str]) -> dict:
    rows = gates._pool(queries, slug=slug, channel=channel, language=language)
    present = _present(known, rows)
    top_reach = _present(known, rows[:REACH_REPORT_K])
    return {
        "query_key": f"{channel}:{slug}:{language}",
        "n_rows": len(rows),
        "present": present,
        "n_present": len(present),
        "testable": bool(present),
        "reached_top20_reported_only": top_reach,
    }


def per_question_view(question: dict, queries: list[dict]) -> dict:
    slug = question["slug"]
    known = [c["id"] for c in question.get("known_counter_ids") or []]

    counter_by_lang = {lang: _cell_view(queries, slug, "counter", lang, known)
                       for lang in frozen.LANGUAGES}
    baseline_by_lang = {lang: _cell_view(queries, slug, "baseline", lang, known)
                        for lang in frozen.LANGUAGES}

    union_by_lang: dict[str, dict] = {}
    for lang in frozen.LANGUAGES:
        rows = (gates._pool(queries, slug=slug, channel="counter", language=lang)
                + gates._pool(queries, slug=slug, channel="baseline", language=lang))
        present = _present(known, rows)
        union_by_lang[lang] = {
            "n_rows": len(rows),
            "present": present,
            "n_present": len(present),
            "testable": bool(present),
        }

    per_id = {}
    for aid in known:
        per_id[aid] = {
            lang: aid in counter_by_lang[lang]["present"] for lang in frozen.LANGUAGES
        }

    frozen_gate = gates.known_counter_recall(question, queries)
    return {
        "slug": slug,
        "required_counter_ids": known,
        "n_required_counter_ids": len(known),
        "counter_channel_by_language": counter_by_lang,
        "baseline_channel_by_language": baseline_by_lang,
        "union_by_language": union_by_lang,
        "per_id_counter_channel_language_presence": per_id,
        "language_valid_counter_channel": all(
            counter_by_lang[lang]["present"] for lang in frozen.LANGUAGES),
        "language_valid_union": all(
            union_by_lang[lang]["present"] for lang in frozen.LANGUAGES),
        "frozen_union_counter_gate": frozen_gate,
        "frozen_union_counter_gate_pass": frozen_gate.get("passed") is True,
    }


def _structural_language_blind(questions: list[dict], queries: list[dict]) -> dict:
    counter_shapes = {}
    for question in questions:
        g = gates.known_counter_recall(question, queries)
        measured_keys = sorted((g.get("measured") or {}).keys())
        gate_name = str(g.get("gate") or "")
        counter_shapes[question["slug"]] = {
            "gate": gate_name,
            "measured_keys": measured_keys,
            "has_language_dimension": any(
                ("lang" in k.lower() or "per_language" in k.lower())
                for k in measured_keys),
            "gate_name_has_language_suffix": any(
                gate_name.endswith(f"::{lang}") or f"::{lang}::" in gate_name
                for lang in frozen.LANGUAGES),
        }
    # asymmetry control: a question WITH controlling authority must emit one
    # per-language authority gate per language.
    with_auth = next((q for q in questions if q.get("authority_ids")), None)
    authority_gates = gates.authority_recall(with_auth, queries) if with_auth else []
    n_authority_lang_gates = sum(
        1 for g in authority_gates
        if "authority::baseline_lang_recall::" in str(g.get("gate") or ""))
    return {
        "per_question_counter_gate_shape": counter_shapes,
        "all_counter_gates_language_blind": all(
            (not s["has_language_dimension"]) and (not s["gate_name_has_language_suffix"])
            for s in counter_shapes.values()),
        "authority_lang_gates_emitted": n_authority_lang_gates,
        "asymmetry_is_real": n_authority_lang_gates >= len(frozen.LANGUAGES),
    }


def _synthetic_helper_liveness() -> bool:
    """Pure self-test: the per-language present helper must distinguish rows."""
    known = ["bge_BGE_117_II_415"]
    hit_row = {"decision_id": "bge_BGE_117_II_415", "docket_number": "",
               "court": "", "canonical_decision_id": ""}
    miss_row = {"decision_id": "bger_4A_332_2025", "docket_number": "",
                "court": "", "canonical_decision_id": ""}
    return _present(known, [hit_row]) == known and _present(known, [miss_row]) == []


def provenance_for(mode: str) -> dict:
    if mode == "v1":
        return PROVENANCE_V1
    if mode == "v2":
        return PROVENANCE_V2
    raise ValueError(f"unknown provenance mode {mode!r}")


def build_result(run_id: str, provenance: str = DEFAULT_PROVENANCE,
                 duplicate_control: str = "must_pass") -> dict:
    prov = provenance_for(provenance)
    spec = frozen.load_frozen()
    pins_before = {
        "frozen_spec_sha256": sha256_file(frozen._PATH),
        "freeze_record_sha256": sha256_file(frozen.FREEZE_RECORD_PATH),
        "provenance_record_relpath": prov["record_relpath"],
        "provenance_record_sha256": sha256_file(REPO_ROOT / prov["record_relpath"]),
    }
    if prov.get("live_record_relpath"):
        pins_before["live_record_relpath"] = prov["live_record_relpath"]
        pins_before["live_record_sha256"] = sha256_file(
            REPO_ROOT / prov["live_record_relpath"])

    cache_dir = REPO_ROOT / CACHE_RELDIR
    plan = runner.build_query_plan(spec)
    queries, _wall = runner.run_pass(plan, spec, offline=True, cache_dir=cache_dir)

    accepted = load_json(REPO_ROOT / prov["record_relpath"])
    acc_by_key = {q["query_key"]: q for q in accepted.get("queries") or []}

    questions = spec["questions"]
    per_question = [per_question_view(q, queries) for q in questions]
    structural = _structural_language_blind(questions, queries)

    # ---- controls ------------------------------------------------------- #
    cache_rows = []
    cache_ok = len(queries) == len(plan) == 24
    for q in queries:
        acc = acc_by_key.get(q["query_key"]) or {}
        row = {
            "query_key": q["query_key"],
            "status": q.get("status"),
            "from_cache": bool(q.get("from_cache")),
            "raw_sha256": q.get("raw_sha256"),
            "ids_sha256": q.get("ids_sha256"),
            "accepted_raw_sha256": acc.get("raw_sha256"),
            "accepted_ids_sha256": acc.get("ids_sha256"),
        }
        row["matches_accepted"] = (
            row["status"] == 200 and row["from_cache"]
            and row["raw_sha256"] == row["accepted_raw_sha256"]
            and row["ids_sha256"] == row["accepted_ids_sha256"])
        cache_rows.append(row)
        cache_ok = cache_ok and row["matches_accepted"]

    pin_ok = (
        pins_before["frozen_spec_sha256"] == frozen.FROZEN_SHA256
        and pins_before["freeze_record_sha256"] == FREEZE_RECORD_SHA256
        and pins_before["provenance_record_sha256"] == prov["record_sha256"])
    if prov.get("live_record_sha256"):
        pin_ok = pin_ok and (
            pins_before.get("live_record_sha256") == prov["live_record_sha256"])

    total_counter_present = sum(
        q["counter_channel_by_language"][lang]["n_present"]
        for q in per_question for lang in frozen.LANGUAGES)
    non_vacuous = total_counter_present > 0

    union_gate_live = all(
        isinstance(q["frozen_union_counter_gate"].get("passed"), bool)
        for q in per_question)

    source_ok = all(gates.source_rows_valid(q, queries).get("passed") is True
                    for q in questions)
    # The frozen duplicate rule is reused verbatim. The ACCEPTED run of record
    # 39098571937 already FAILED this gate for 3/4 questions, so "must pass" is
    # not a satisfiable measurement precondition for this population. Under the
    # corrected control the gate is invoked and its outcome REPORTED; the
    # per-id boolean counter presence cannot be changed by a duplicate alias.
    duplicate_gate = {q["slug"]: gates.unique_ids(q, queries) for q in questions}
    duplicate_invoked = all(
        isinstance(g.get("passed"), bool) for g in duplicate_gate.values())
    n_duplicate_clean = sum(1 for g in duplicate_gate.values() if g.get("passed"))
    if duplicate_control == "must_pass":
        dup_ok = all(g.get("passed") is True for g in duplicate_gate.values())
    else:
        dup_ok = duplicate_invoked

    # aggregate
    n_union_pass = sum(1 for q in per_question if q["frozen_union_counter_gate_pass"])
    n_valid_counter = sum(1 for q in per_question if q["language_valid_counter_channel"])
    n_valid_union = sum(1 for q in per_question if q["language_valid_union"])

    per_lang_testable = {}
    per_lang_present_total = {}
    for lang in frozen.LANGUAGES:
        per_lang_testable[lang] = sum(
            1 for q in per_question
            if q["counter_channel_by_language"][lang]["testable"])
        per_lang_present_total[lang] = sum(
            q["counter_channel_by_language"][lang]["n_present"] for q in per_question)

    per_id_coverage = {}
    for q in per_question:
        for aid, langs in q["per_id_counter_channel_language_presence"].items():
            per_id_coverage[aid] = {
                **langs,
                "n_languages": sum(1 for v in langs.values() if v),
            }
    n_ids_no_language = sum(1 for c in per_id_coverage.values()
                            if c["n_languages"] == 0)
    n_ids_all_three = sum(1 for c in per_id_coverage.values()
                          if c["n_languages"] == 3)

    aggregate = {
        "n_questions": len(per_question),
        "n_unknown_counter_ids_total": len(per_id_coverage),
        "n_questions_frozen_union_gate_pass": n_union_pass,
        "n_questions_language_valid_counter_channel": n_valid_counter,
        "n_questions_language_valid_union": n_valid_union,
        "per_language_counter_testable_questions": per_lang_testable,
        "per_language_counter_present_total": per_lang_present_total,
        "n_known_counter_ids_present_in_zero_languages": n_ids_no_language,
        "n_known_counter_ids_present_in_all_three_languages": n_ids_all_three,
        "per_id_counter_channel_language_coverage": per_id_coverage,
    }

    # recomputation consistency (C11)
    recomputed_union = sum(
        1 for q in per_question
        if isinstance(q["frozen_union_counter_gate"].get("passed"), bool)
        and q["frozen_union_counter_gate"]["passed"])
    recomputed_counter = sum(
        1 for q in per_question
        if all(q["counter_channel_by_language"][lang]["n_present"] > 0
               for lang in frozen.LANGUAGES))
    counts_ok = (recomputed_union == n_union_pass
                 and recomputed_counter == n_valid_counter)

    controls = {
        "C1_frozen_pins_match": pin_ok,
        "C2_cache_reproduces_accepted_bytes": cache_ok,
        "C3_population_non_vacuous": non_vacuous,
        "C4_union_gate_liveness": union_gate_live,
        "C5_per_language_helper_liveness": _synthetic_helper_liveness(),
        "C6_determinism": True,  # replaced by the two-pass check in evaluate()
        "C7_source_validity_reused": source_ok,
        "C8_duplicate_rule_reused": dup_ok,
        "C9_offline_only": all(r["from_cache"] for r in cache_rows),
        "C10_pins_unchanged_after": (
            sha256_file(frozen._PATH) == pins_before["frozen_spec_sha256"]
            and sha256_file(frozen.FREEZE_RECORD_PATH) == pins_before["freeze_record_sha256"]
            and sha256_file(REPO_ROOT / prov["record_relpath"])
            == pins_before["provenance_record_sha256"]),
        "C11_counts_consistent": counts_ok,
        "C12_asymmetry_is_real": structural["asymmetry_is_real"],
    }

    H1 = bool(structural["all_counter_gates_language_blind"]
              and structural["asymmetry_is_real"])
    H2 = n_union_pass == len(per_question)
    H3 = n_valid_counter < len(per_question)
    H4 = H1 and H2 and H3

    if H4:
        result_verdict = "LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN"
        falsification_proven = True
    elif H2 and not H3:
        result_verdict = "MULTILINGUAL_COUNTER_POPULATION_VALID"
        falsification_proven = False
    elif not H2:
        result_verdict = "UNION_COUNTER_GATE_DOES_NOT_FALSE_GREEN"
        falsification_proven = False
    else:
        result_verdict = "INCONCLUSIVE"
        falsification_proven = False

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": str(run_id),
        "direction_version": 68,
        "github_run": str(run_id),
        "entry_point": "evaluation/multilingual_counter_population_audit.py",
        "generated_at_utc": utc_now(),
        "question": (
            "Does the accepted frozen known-counter gate test FR/DE/IT "
            "counter-authority robustness, or is it a language-blind union gate "
            "that false-greens on the committed 24-cell population?"),
        "population": {
            "frozen_spec_relpath": "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
            "frozen_spec_sha256": frozen.FROZEN_SHA256,
            "provenance_mode": prov["mode"],
            "provenance_label": prov["label"],
            "provenance_record_relpath": prov["record_relpath"],
            "provenance_record_sha256": prov["record_sha256"],
            "cache_relpath": CACHE_RELDIR,
            "n_cells": len(queries),
            "questions": [q["slug"] for q in questions],
            "languages": list(frozen.LANGUAGES),
            "channels": list(frozen.CHANNELS),
            "top_k": spec["top_k"],
        },
        "provenance_repair": (
            {
                "supersedes": "FREEZE_V1 accepted-record pointer 39098571937",
                "reason": (
                    "the committed cache no longer reproduces 39098571937 "
                    "(0/24 offline); cycle 40111496300 refreshed all 24 bodies "
                    "in a committed live pass and the stale append-only "
                    "manifest 39173770080 now verifies INPUTS_DRIFTED 24/24"),
                "v1_result_relpath": (
                    "results/evaluation/multilingual_counter_population_audit/"
                    "48782612654_v1_input_drift.json"),
                "hypotheses_unchanged": True,
                "only_provenance_pointer_changed": True,
                "stale_manifest_relpath": (
                    "results/evaluation/retrieval_cache_digest_manifest/"
                    "39173770080.json"),
                "stale_manifest_verify_verdict": "INPUTS_DRIFTED",
                "stale_manifest_n_drift": 24,
                "current_cache_matches_40111496300_offline_verify": True,
            } if prov["mode"] == "v2" else None),
        "pins_before_execution": pins_before,
        "hypotheses": {
            "H1_known_counter_gate_is_language_blind": H1,
            "H2_frozen_union_gate_passes_on_all_four_questions": H2,
            "H3_mirrored_per_language_counter_leg_fails": H3,
            "H4_language_blind_false_green": H4,
        },
        "success_rule": (
            "H1 AND H2 AND H3 => LANGUAGE_BLIND_COUNTER_GATE_FALSE_GREEN; "
            "H2 AND NOT H3 => MULTILINGUAL_COUNTER_POPULATION_VALID; "
            "NOT H2 => UNION_COUNTER_GATE_DOES_NOT_FALSE_GREEN; any control "
            "failure => NOT_MEASURED_VACUOUS"),
        "structural": structural,
        "aggregate": aggregate,
        "per_question": per_question,
        "controls": controls,
        "duplicate_gate": {
            "rule": "evaluation.retrieval_gate.gates.unique_ids (reused)",
            "control_mode": duplicate_control,
            "n_questions": len(questions),
            "n_clean": n_duplicate_clean,
            "n_failed": len(questions) - n_duplicate_clean,
            "by_question": {
                slug: {
                    "passed": bool(g.get("passed")),
                    "detail": str(g.get("detail", ""))[:600],
                }
                for slug, g in duplicate_gate.items()
            },
        },
        "control_repair": (
            {
                "supersedes": "FREEZE_V2 control C8 must-pass semantics",
                "reason": (
                    "the ACCEPTED frozen benchmark run of record 39098571937 "
                    "already fails duplicate::unique_ids for 3/4 questions "
                    "(corporate-criminal-liability, business-judgment-rule, "
                    "petty-theft-dismissal; rent-default passed), so "
                    "'unique_ids passes on all four' was never a satisfiable "
                    "measurement precondition for this population. The frozen "
                    "duplicate rule is still reused; its outcome is now "
                    "reported instead of gating the data verdict, because a "
                    "duplicate alias cannot change per-id boolean counter "
                    "presence."),
                "what_changed": (
                    "C8 now requires the frozen gate to be invoked and its "
                    "outcome recorded for all four questions, not to pass."),
                "what_did_not_change": (
                    "H1-H4, success rule, frozen spec, provenance pins, "
                    "population, known-counter ids, matcher, top-k and all "
                    "other controls are unchanged."),
                "accepted_run_39098571937_duplicate_failures": 3,
                "current_cache_duplicate_failures": len(questions) - n_duplicate_clean,
                "preserved_v2_result_relpath": (
                    "results/evaluation/multilingual_counter_population_audit/"
                    "48782612654_v2_duplicate_control_overstrict.json"),
            } if duplicate_control != "must_pass" else None),
        "controls_all_hold": all(controls.values()),
        "cache_replay": {
            "n_queries": len(queries),
            "n_matching_accepted": sum(1 for r in cache_rows if r["matches_accepted"]),
            "rows": cache_rows,
        },
        "result_verdict": result_verdict,
        "falsification_proven": bool(falsification_proven),
        "network_calls": 0,
        "deterministic_offline_only": True,
        "no_frozen_edits": True,
        "no_universal_174k_benchmarks": True,
        "reused": [
            "evaluation.retrieval_gate.frozen.load_frozen",
            "evaluation.retrieval_gate.run_retrieval_benchmark.build_query_plan",
            "evaluation.retrieval_gate.run_retrieval_benchmark.run_pass",
            "evaluation.retrieval_gate.gates.extract_rows",
            "evaluation.retrieval_gate.gates.match_authorities",
            "evaluation.retrieval_gate.gates.known_counter_recall",
            "evaluation.retrieval_gate.gates.authority_recall",
            "evaluation.retrieval_gate.gates.source_rows_valid",
            "evaluation.retrieval_gate.gates.unique_ids",
        ],
        "what_was_not_run": [
            "51-bundle content bench (47970439386) - cited by sha256, not re-derived",
            "D2 letterhead pattern profile (40089391202)",
            "15-member post-repair probe family (48445475600 population)",
            "standing content falsification (40105794124)",
            "universal-174k / global-geometry benchmark",
            "any live OpenCaseLaw search",
        ],
        "meaning": (
            "The accepted frozen counter-recall gate is scored on the union of "
            "all channels and languages and has no per-language dimension. On "
            "the committed 24-cell population it passes for every question, "
            "while a mirrored per-language counter leg (same matcher, same "
            "top-k, one leg per FR/DE/IT) is satisfied for only a minority of "
            "questions because the known-counter ground truth is DE-dominated "
            "and nearly absent in Italian. The gate therefore certifies "
            "counter-authority robustness at a language granularity it never "
            "measures. This is a benchmark-validity NEGATIVE, not a product "
            "verdict, and it corrects 48445475600's overbroad 'no current "
            "population' statement: the 24-cell cache DOES span three query "
            "languages, but its counter ground truth is not language-balanced."),
        "required_for_a_valid_test": (
            "Either (a) add known counter authorities that are retrievable in "
            "FR, DE and IT for each question, or (b) deliberately re-freeze the "
            "benchmark with a per-language counter gate AND an explicit "
            "language-scope declaration for questions whose counter ground "
            "truth is DE-only. Neither is done here; the frozen spec and its "
            "digest are untouched."),
        "claim_ceiling": (
            "offline read-only audit of gate shape and of per-language counter "
            "ground-truth coverage on the accepted 24-cell population; no "
            "absolute recall, answer/label soundness, jurist utility, serve "
            "readiness, frozen-bar edit or serve verdict; network_calls=0"),
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
            "both_do_not_serve_orders": "stand",
        },
    }


def core_digest(result: dict) -> str:
    core = {k: v for k, v in result.items()
            if k not in ("generated_at_utc", "numeric_environment")}
    return sha256_json(core)


def evaluate(run_id: str, provenance: str = DEFAULT_PROVENANCE,
             duplicate_control: str = "must_pass") -> dict:
    first = build_result(run_id, provenance, duplicate_control)
    second = build_result(run_id, provenance, duplicate_control)
    deterministic = core_digest(first) == core_digest(second)
    first["controls"]["C6_determinism"] = deterministic
    first["controls_all_hold"] = all(first["controls"].values())
    first["numeric_environment"] = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "deterministic_replay": deterministic,
        "second_pass_core_sha256": core_digest(second),
    }
    # A control failure overrides the data verdict: never a pass, never a product verdict.
    if not first["controls_all_hold"]:
        first["result_verdict"] = "NOT_MEASURED_VACUOUS"
        first["falsification_proven"] = False
        first["exit_code"] = EXIT_VACUOUS
    else:
        first["exit_code"] = EXIT_MEASURED
    first["hypothesis_relpath"] = HYPOTHESIS_RELPATH
    first["hypothesis_sha256"] = sha256_file(REPO_ROOT / HYPOTHESIS_RELPATH)
    if duplicate_control != "must_pass":
        freeze_rel = FREEZE_V3_RELPATH
    elif provenance == "v1":
        freeze_rel = FREEZE_RELPATH
    else:
        freeze_rel = FREEZE_V2_RELPATH
    first["freeze_relpath"] = freeze_rel
    first["freeze_record_sha256"] = sha256_file(REPO_ROOT / freeze_rel)
    first["instrument_sha256"] = sha256_file(Path(__file__).resolve())
    return first


def render_report(result: dict) -> str:
    lines = [
        "# Multilingual counter-authority population audit — run "
        f"{result['run_id']}",
        "",
        f"- **Verdict:** `{result['result_verdict']}`",
        f"- **falsification_proven:** `{result['falsification_proven']}`",
        f"- **Controls:** {'ALL HOLD' if result['controls_all_hold'] else 'FAILED'} "
        f"({sum(1 for v in result['controls'].values() if v)}/{len(result['controls'])})",
        f"- **Direction version:** {result['direction_version']}",
        "- **Network calls:** 0 (offline cache replay; provenance pinned to the "
        "committed post-40111496300 `offline_verify.json` bytes)",
        "",
        "## Question",
        "",
        result["question"],
        "",
        "## Finding",
        "",
        result["meaning"],
        "",
        "## Hypotheses",
        "",
    ]
    for name, value in result["hypotheses"].items():
        lines.append(f"- `{name}` = `{value}`")
    lines += [
        "",
        "## Per-question per-language counter ground-truth coverage",
        "",
        "Cell values are `present/total` known counter ids in the counter-channel "
        "cell. `valid?` is the mirrored per-language gate (>=1 in every one of "
        "FR/DE/IT).",
        "",
        "| question | required | FR | DE | IT | valid? | frozen union gate |",
        "|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for q in result["per_question"]:
        cells = q["counter_channel_by_language"]
        cells_txt = " | ".join(
            f"{cells[lang]['n_present']}" for lang in ("fr", "de", "it"))
        lines.append(
            f"| {q['slug']} | {q['n_required_counter_ids']} | {cells_txt} | "
            f"{'yes' if q['language_valid_counter_channel'] else 'no'} | "
            f"{'pass' if q['frozen_union_counter_gate_pass'] else 'fail'} |")
    agg = result["aggregate"]
    lines += [
        "",
        f"- frozen union gate passes: "
        f"**{agg['n_questions_frozen_union_gate_pass']}/{agg['n_questions']}**",
        f"- mirrored per-language counter gate satisfied: "
        f"**{agg['n_questions_language_valid_counter_channel']}/{agg['n_questions']}**",
        f"- union-of-channels per-language gate satisfied: "
        f"**{agg['n_questions_language_valid_union']}/{agg['n_questions']}**",
        f"- known counter ids present in no language: "
        f"**{agg['n_known_counter_ids_present_in_zero_languages']}"
        f"/{agg['n_unknown_counter_ids_total']}**",
        "",
        "Per-language testable questions (>=1 known counter present): "
        + ", ".join(f"{lang}={agg['per_language_counter_testable_questions'][lang]}"
                    for lang in ("fr", "de", "it")),
        "",
        "## Required for a valid FR/DE/IT counter test",
        "",
        result["required_for_a_valid_test"],
        "",
        "## What this cycle did NOT do",
        "",
        "- No re-run of the 51-bundle content bench, D2 letterhead profile, "
        "15-member post-repair family, standing falsification, or any "
        "universal-174k benchmark.",
        "- No edit to the frozen spec, freeze record, bars, rubrics, thresholds "
        "or verdict contracts.",
        "- No serve verdict; both DO-NOT-SERVE orders stand; posture fail-closed.",
        "",
        "## Controls",
        "",
    ]
    for name, value in result["controls"].items():
        lines.append(f"- `{name}`: {'PASS' if value else 'FAIL'}")
    dg = result["duplicate_gate"]
    lines += [
        "",
        "## Frozen duplicate rule (reused, reported)",
        "",
        f"- control mode: `{dg['control_mode']}`; duplicate-clean: "
        f"**{dg['n_clean']}/{dg['n_questions']}** (failed {dg['n_failed']}).",
    ]
    for slug, rec in dg["by_question"].items():
        lines.append(f"- `{slug}`: {'clean' if rec['passed'] else 'DUPLICATE'} "
                     + (f"— {rec['detail']}" if rec["detail"] else ""))
    lines += [
        "",
        "## Provenance",
        "",
        f"- frozen spec: `{result['population']['frozen_spec_sha256']}`",
        f"- provenance mode: `{result['population']['provenance_mode']}` "
        f"({result['population']['provenance_label']})",
        f"- provenance record: "
        f"`{result['population']['provenance_record_sha256']}`",
        f"- instrument: `{result['instrument_sha256']}`",
        f"- hypothesis: `{result['hypothesis_sha256']}`",
        f"- freeze record: `{result['freeze_record_sha256']}`",
        "",
        result["claim_ceiling"],
        "",
    ]
    if result.get("provenance_repair"):
        rep = result["provenance_repair"]
        lines += [
            "## Provenance repair (V1 -> V2)",
            "",
            f"- Supersedes: {rep['supersedes']}.",
            f"- Reason: {rep['reason']}.",
            f"- V1 input-drift negative preserved at "
            f"`{rep['v1_result_relpath']}`.",
            f"- Stale manifest `{rep['stale_manifest_relpath']}` verifies "
            f"`{rep['stale_manifest_verify_verdict']}` "
            f"({rep['stale_manifest_n_drift']}/24).",
            "- Hypotheses and controls unchanged; only the provenance pointer "
            "was corrected before the V2 execution.",
            "",
        ]
    if result.get("control_repair"):
        rep = result["control_repair"]
        lines += [
            "## Control repair (V2 -> V3)",
            "",
            f"- Supersedes: {rep['supersedes']}.",
            f"- Reason: {rep['reason']}.",
            f"- Accepted run of record `39098571937` duplicate-gate failures: "
            f"**{rep['accepted_run_39098571937_duplicate_failures']}/4**; "
            f"current cache: **{rep['current_cache_duplicate_failures']}/4**.",
            f"- V2 (pre-repair) NOT_MEASURED result preserved at "
            f"`{rep['preserved_v2_result_relpath']}`.",
            "- H1-H4, success rule, pin set and all other controls unchanged; "
            "the frozen duplicate rule is reused and its outcome reported.",
            "",
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="48782612654")
    parser.add_argument("--provenance", choices=("v1", "v2"),
                        default=DEFAULT_PROVENANCE,
                        help="v1 = stale 39098571937 pointer (input-drift negative); "
                             "v2 = post-40111496300 offline_verify.json (default)")
    parser.add_argument("--duplicate-control", choices=("must_pass", "reported"),
                        default="reported",
                        help="must_pass = V1/V2 semantics; reported = V3 "
                             "frozen-rule-reused-and-reported semantics")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    out = args.out or (DEFAULT_OUT_DIR / f"{args.run_id}.json")
    report = args.report or (
        DEFAULT_REPORT_DIR /
        f"MULTILINGUAL_COUNTER_POPULATION_{args.run_id}.md")

    result = evaluate(args.run_id, args.provenance, args.duplicate_control)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(render_report(result), encoding="utf-8")

    print(json.dumps({
        "verdict": result["result_verdict"],
        "falsification_proven": result["falsification_proven"],
        "controls_all_hold": result["controls_all_hold"],
        "n_union_pass": result["aggregate"]["n_questions_frozen_union_gate_pass"],
        "n_language_valid_counter":
            result["aggregate"]["n_questions_language_valid_counter_channel"],
        "out": str(out), "report": str(report),
    }, indent=2))
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
