#!/usr/bin/env python3
"""Per-language FR/DE/IT counter-authority recall benchmark (run 48837319092).

WHAT THIS IS
------------
The smallest executable retrieval / counter-authority benchmark that can
falsify the query-map product's language-robustness requirement, built on the
ONE accepted population that already carries per-language queries AND frozen
known-counter ground truth: the frozen retrieval benchmark
(``evaluation/retrieval_gate/frozen_retrieval_benchmark.json``) replayed over
the lane's 24 committed OpenCaseLaw HTTP-200 cache envelopes.

It asks exactly one NEW question the accepted cycle 40111496300 left open::

    For each frozen question, does the explicit counter pass reach the frozen
    known counter authorities in EVERY query language (fr/de/it), or is that
    reach confined to a subset of languages -> a language-specific counter
    blind spot?

40111496300 reported per-QUESTION aggregates only (known-counter reach
3/9, 4/6, 1/4, 6/9). It never broke the counter reach down by query language,
so the lane's required FR/DE/IT counter-robustness property was never
measured. This instrument measures it.

REUSE-FIRST (no re-implementation of frozen logic)
--------------------------------------------------
* query plan + offline replay: ``evaluation.retrieval_gate.run_retrieval_benchmark``
  (``build_query_plan`` / ``run_pass``) using the accepted
  ``evaluation.retrieval_gate.client.SearchClient`` in offline mode;
* row extraction + frozen-id matching: ``evaluation.retrieval_gate.gates``
  (``extract_rows``, ``match_authorities``, ``_pool``) and
  ``evaluation.retrieval_gate.frozen`` (``normalize_text``);
* query-language classifier: ``evaluation.multilingual_counter_probe_validity
  .classify_query_language`` (accepted).

No threshold, predicate, population member, token table or success rule is
defined outside the committed hypothesis. The only new logic is the
per-language aggregation of already-accepted reach/marker predicates and the
coverage rule, all frozen BEFORE execution.

It runs STRICTLY OFFLINE (network_calls=0), re-runs NO universal-174k benchmark
and re-runs NONE of the content bench / D2 profile / standing falsification.

Exit codes (frozen in the hypothesis):
  0  COUNTER_LANGUAGE_ROBUST (no partial question)
  1  PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER (>=1 partial question)
  2  NOT_MEASURABLE_VACUOUS / environment or control failure
  3  frozen-spec mutation detected during execution
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.retrieval_gate.run_retrieval_benchmark import (  # noqa: E402
    build_query_plan, run_pass,
)
from evaluation.multilingual_counter_probe_validity import (  # noqa: E402
    classify_query_language,
)

SCHEMA = "lex-evaluation-multilingual-counter-recall/1"
HYPOTHESIS_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_FREEZE_V1.json")
DEFAULT_SPEC = _REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
DEFAULT_CACHE = _REPO_ROOT / "results/evaluation/retrieval_benchmark/cache"
DEFAULT_OUT_DIR = _REPO_ROOT / "results/evaluation/multilingual_counter_recall"
DEFAULT_REPORT_DIR = _REPO_ROOT / "reports/evaluation"

FROZEN_SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
FROZEN_CACHE_MANIFEST_SHA256 = (
    "cd33aa15592691254bb85de57151d871e28eff75329879c03c9d4368e12aad4c")

EXIT_ROBUST = 0
EXIT_FALSIFIED = 1
EXIT_VACUOUS = 2
EXIT_SPEC_MUTATED = 3

#: disclosed raw-union cross-check against the accepted 40111496300 aggregate
#: (reported, NEVER used as a pass/fail control; see the hypothesis).
ACCEPTED_40111496300_KNOWN_COUNTER_REACH = {
    "rent-default": 3,
    "corporate-criminal-liability": 4,
    "business-judgment-rule": 1,
    "petty-theft-dismissal": 6,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def _rel(path: Path) -> str:
    """Repo-relative description where possible; keep external paths verbatim.

    Tests deliberately replay tampered caches from a pytest tmp dir, so the
    provenance field must not depend on the path being under the repo root.
    """
    try:
        return str(path.resolve().relative_to(_REPO_ROOT))
    except ValueError:
        return str(path)


def cache_manifest(cache_dir: Path) -> tuple[str, list[dict]]:
    """Content-addressed manifest of {url, body_sha256, status} envelopes."""
    entries: list[dict] = []
    for path in sorted(cache_dir.glob("*/*.json")):
        try:
            env = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        entries.append({"url": str(env.get("url") or ""),
                        "body_sha256": str(env.get("body_sha256") or ""),
                        "status": env.get("status")})
    entries.sort(key=lambda e: e["url"])
    digest = hashlib.sha256(json.dumps(
        entries, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return digest, entries


def marker_fire(question: dict, rows: list[dict]) -> bool:
    """Re-state gates.limiting_marker_verified's boolean on an explicit row pool.

    The token extraction is the frozen ``queries.norm_tokens`` /
    ``queries.limitation_tokens`` and ``frozen.normalize_text``; nothing is
    re-tuned. Only the boolean is needed for per-language coverage.
    """
    norm_tokens = [frozen.normalize_text(t)
                   for t in question["queries"].get("norm_tokens") or []]
    lim_tokens = [frozen.normalize_text(t)
                  for t in question["queries"].get("limitation_tokens") or []]
    for row in rows:
        text = frozen.normalize_text(row.get("text_head"))
        if any(t and t in text for t in norm_tokens) and \
                any(t and t in text for t in lim_tokens):
            return True
    return False


def _reach(known: list[str], rows: list[dict]) -> dict:
    matched = gates.match_authorities(known, rows)
    hits = sorted(a for a, core in matched.items() if core)
    return {
        "reach_n": len(hits),
        "expected": len(known),
        "hits": hits,
        "missing": sorted(set(known) - set(hits)),
        "n_rows": len(rows),
    }


def coverage_for(per_language: dict) -> list[str]:
    """Languages whose COUNTER channel reached >=1 frozen known counter."""
    return sorted(lang for lang, rec in per_language.items()
                  if rec["counter_channel"]["reach_n"] >= 1)


def verdict_for(coverage_by_question: list[list[str]],
                total_counter_hits: int) -> tuple[str, int]:
    """Frozen coverage -> verdict rule (pure; contract-tested)."""
    n_langs = len(frozen.LANGUAGES)
    if total_counter_hits == 0:
        return "NOT_MEASURABLE_VACUOUS", EXIT_VACUOUS
    if any(bool(cov) and len(cov) < n_langs for cov in coverage_by_question):
        return "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER", EXIT_FALSIFIED
    return "COUNTER_LANGUAGE_ROBUST", EXIT_ROBUST


def evaluate(run_id: str, spec_path: Path, cache_dir: Path) -> dict:
    hyp_path = _REPO_ROOT / HYPOTHESIS_RELPATH
    freeze_path = _REPO_ROOT / FREEZE_RELPATH
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    hyp_sha = sha256_file(hyp_path)
    hypothesis_pin_ok = (hyp_sha == freeze.get("hypothesis_sha256_at_freeze"))

    spec_sha_before = sha256_file(spec_path)
    manifest_before, entries_before = cache_manifest(cache_dir)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    plan = build_query_plan(spec)
    queries, elapsed = run_pass(plan, spec, offline=True, cache_dir=cache_dir)

    # C3: every planned query replayed from cache with the recorded body sha.
    by_url = {e["url"]: e for e in entries_before}
    cache_pin_misses = []
    for q in queries:
        env = by_url.get(q.get("url") or "")
        if q.get("status") != 200 or not q.get("from_cache"):
            cache_pin_misses.append({"query_key": q.get("query_key"),
                                     "reason": "not a cached HTTP-200 replay"})
        elif env is None or env.get("body_sha256") != q.get("raw_sha256"):
            cache_pin_misses.append({"query_key": q.get("query_key"),
                                     "reason": "raw_sha256 != envelope body_sha256"})

    # C4: independent accepted classifier agrees with the declared plan language.
    lang_mismatches = []
    for q in queries:
        classified = classify_query_language(str(q.get("query") or ""))
        if classified != q.get("language"):
            lang_mismatches.append({"query_key": q.get("query_key"),
                                    "declared": q.get("language"),
                                    "classified": classified})

    per_question = []
    total_counter_hits = 0
    for question in spec["questions"]:
        slug = question["slug"]
        known = [c["id"] for c in question.get("known_counter_ids") or []]
        per_language = {}
        for lang in frozen.LANGUAGES:
            counter_rows = gates._pool(queries, slug=slug, channel="counter",
                                       language=lang)
            baseline_rows = gates._pool(queries, slug=slug, channel="baseline",
                                        language=lang)
            counter = _reach(known, counter_rows)
            baseline = _reach(known, baseline_rows)
            per_language[lang] = {
                "counter_channel": counter,
                "baseline_channel": baseline,
                "counter_marker_fire": marker_fire(question, counter_rows),
                "baseline_marker_fire": marker_fire(question, baseline_rows),
            }
            total_counter_hits += counter["reach_n"]
        coverage = coverage_for(per_language)
        marker_coverage = sorted(lang for lang, rec in per_language.items()
                                 if rec["counter_marker_fire"])
        partial = bool(coverage) and len(coverage) < len(frozen.LANGUAGES)
        # disclosed cross-check vs the accepted per-question aggregate
        union_rows = gates._pool(queries, slug=slug)
        union = _reach(known, union_rows)
        accepted = ACCEPTED_40111496300_KNOWN_COUNTER_REACH.get(slug)
        per_question.append({
            "slug": slug,
            "known_counter_ids": known,
            "per_language": per_language,
            "counter_language_coverage": coverage,
            "counter_marker_language_coverage": marker_coverage,
            "question_partial": partial,
            "raw_union_reach": union["reach_n"],
            "accepted_40111496300_known_counter_reach": accepted,
            "raw_union_vs_accepted_matches": union["reach_n"] == accepted,
            "raw_union_disclosure": (
                "raw per-language union vs accepted 40111496300 merged-bundle "
                "aggregate; the accepted figure is computed on the producer's "
                "deduplicated/merged decision set, so a difference is a "
                "population-construction effect and is disclosed, not contested"
            ) if union["reach_n"] != accepted else
            "raw per-language union equals the accepted 40111496300 aggregate",
        })

    any_partial = any(p["question_partial"] for p in per_question)
    verdict, exit_code = verdict_for(
        [p["counter_language_coverage"] for p in per_question],
        total_counter_hits)
    if any_partial != (verdict == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER") \
            and verdict != "NOT_MEASURABLE_VACUOUS":
        # internal consistency guard: the recorded per-question partial flags
        # must agree with the frozen coverage verdict.
        verdict, exit_code = "NOT_MEASURED_CONTROL_FAILURE", EXIT_VACUOUS

    spec_sha_after = sha256_file(spec_path)
    manifest_after, entries_after = cache_manifest(cache_dir)

    controls = {
        "C1_frozen_spec_sha_unchanged": {
            "passed": (spec_sha_before == FROZEN_SPEC_SHA256
                       and spec_sha_after == FROZEN_SPEC_SHA256),
            "observed": {"before": spec_sha_before, "after": spec_sha_after},
            "expected": FROZEN_SPEC_SHA256,
        },
        "C2_cache_manifest_unchanged": {
            "passed": (manifest_before == FROZEN_CACHE_MANIFEST_SHA256
                       and manifest_after == FROZEN_CACHE_MANIFEST_SHA256),
            "observed": {"before": manifest_before, "after": manifest_after},
            "expected": FROZEN_CACHE_MANIFEST_SHA256,
        },
        "C3_offline_cache_pins_match": {
            "passed": (len(cache_pin_misses) == 0 and len(queries) == len(plan)),
            "observed": {"n_queries": len(queries), "n_planned": len(plan),
                         "n_cache_misses": len(cache_pin_misses),
                         "misses": cache_pin_misses[:8]},
            "expected": "24/24 offline cached HTTP-200 replays with matching body sha",
        },
        "C4_query_language_classifier_agrees": {
            "passed": (len(lang_mismatches) == 0),
            "observed": {"n_mismatches": len(lang_mismatches),
                         "mismatches": lang_mismatches[:8]},
            "expected": "accepted classifier == declared language for all 24",
        },
        "C5_non_vacuity": {
            "passed": total_counter_hits > 0,
            "observed": {"total_counter_channel_known_counter_hits": total_counter_hits},
            "expected": "> 0",
        },
        "hypothesis_pin_matches_freeze": {
            "passed": hypothesis_pin_ok,
            "observed": {"hypothesis_sha256": hyp_sha},
            "expected": freeze.get("hypothesis_sha256_at_freeze"),
        },
        "pins_before_and_after_match": {
            "passed": (spec_sha_before == spec_sha_after
                       and manifest_before == manifest_after),
            "observed": {"spec": [spec_sha_before, spec_sha_after],
                         "cache_manifest": [manifest_before, manifest_after]},
            "expected": "identical before and after",
        },
    }
    controls_all_hold = all(c["passed"] for c in controls.values())
    if spec_sha_after != spec_sha_before:
        exit_code = EXIT_SPEC_MUTATED
        verdict = "FROZEN_SPEC_MUTATED_DURING_EXECUTION"
    elif not controls_all_hold:
        exit_code = EXIT_VACUOUS
        verdict = "NOT_MEASURED_CONTROL_FAILURE"

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": run_id,
        "generated_at_utc": _utc_now(),
        "verdict": verdict,
        "exit_code": exit_code,
        "falsification_proven": verdict == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER",
        "controls_all_hold": controls_all_hold,
        "controls": controls,
        "frozen_inputs": {
            "spec": {"path": _rel(spec_path),
                     "sha256_before": spec_sha_before,
                     "sha256_after": spec_sha_after},
            "cache": {"path": _rel(cache_dir),
                      "manifest_sha256_before": manifest_before,
                      "manifest_sha256_after": manifest_after,
                      "n_envelopes": len(entries_before)},
            "hypothesis": {"path": HYPOTHESIS_RELPATH, "sha256": hyp_sha},
            "freeze": {"path": FREEZE_RELPATH,
                       "sha256": sha256_file(freeze_path)},
        },
        "population": {
            "n_questions": len(spec["questions"]),
            "languages": list(frozen.LANGUAGES),
            "channels": list(frozen.CHANNELS),
            "n_queries": len(plan),
        },
        "verdict_rule": {
            "question_partial": "counter_language_coverage non-empty AND < 3 languages",
            "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER": "at least one question_partial",
            "COUNTER_LANGUAGE_ROBUST": "no question_partial",
            "NOT_MEASURABLE_VACUOUS": "every question has empty counter_language_coverage",
        },
        "questions": per_question,
        "questions_partial": [p["slug"] for p in per_question if p["question_partial"]],
        "network_calls": 0,
        "offline_replay_seconds": elapsed,
        "no_universal_174k_benchmarks": True,
        "no_frozen_edits": True,
        "claim_ceiling": (
            "Measures the plain OpenCaseLaw result set (the frozen spec's own "
            "baseline_definition) plus the explicit counter query per language, "
            "matched against the frozen known_counter_ids by the accepted "
            "match_authorities helper. It does NOT claim Product's own reranker "
            "behaviour, label soundness / absolute recall bars, serve readiness, "
            "packet admission, jurist utility, legal relevance of a missed "
            "authority, a calibrated counter classifier, or anything about the "
            "universal 174k geometry. The counter marker rule is lexical. No "
            "frozen bar, rubric, threshold, verdict contract or input is edited."
        ),
    }


def render_report(record: dict) -> str:
    lines = [
        f"# Multilingual (FR/DE/IT) counter-authority recall benchmark — run {record['run_id']}",
        "",
        f"- Schema: `{record['schema']}`",
        f"- Verdict: **{record['verdict']}** (exit {record['exit_code']})",
        f"- Falsification proven: **{record['falsification_proven']}**",
        f"- Controls all hold: **{record['controls_all_hold']}**",
        f"- Population: {record['population']['n_questions']} frozen questions × "
        f"{'/'.join(record['population']['languages'])} × "
        f"{'/'.join(record['population']['channels'])} = "
        f"{record['population']['n_queries']} cached OpenCaseLaw queries",
        f"- Frozen spec sha256 `{record['frozen_inputs']['spec']['sha256_before']}`",
        f"- Cache manifest sha256 `{record['frozen_inputs']['cache']['manifest_sha256_before']}` "
        f"({record['frozen_inputs']['cache']['n_envelopes']} envelopes)",
        f"- Network calls: {record['network_calls']} (strict offline replay)",
        "",
        "## Core finding",
        "",
    ]
    if record["verdict"] == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER":
        lines.append(
            "The explicit counter pass is **language-dependent** on real cached "
            "OpenCaseLaw rows. On the questions below the frozen known counter "
            "authorities are reached by only a subset of query languages, so the "
            "lane's FR/DE/IT counter-robustness requirement FAILS on this population.")
    elif record["verdict"] == "COUNTER_LANGUAGE_ROBUST":
        lines.append(
            "No question shows partial language coverage: the FR/DE/IT counter "
            "reach is uniform (all-three or vacuous). The requirement is not "
            "falsified on this population.")
    else:
        lines.append(
            "The population is vacant (no language reaches any known counter in "
            "the counter channel) or a control failed; this must NOT be quoted "
            "as a robustness pass.")
    lines += [
        "",
        "## Per-question, per-language counter reach (measured, not thresholded)",
        "",
        "| question | lang | counter reach | baseline reach | counter marker | "
        "counter language coverage |",
        "|---|---|---|---|---|---|",
    ]
    for q in record["questions"]:
        cov = ",".join(q["counter_language_coverage"]) or "∅"
        for lang in ("fr", "de", "it"):
            r = q["per_language"][lang]
            c, b = r["counter_channel"], r["baseline_channel"]
            lines.append(
                f"| {q['slug']} | {lang} | {c['reach_n']}/{c['expected']} | "
                f"{b['reach_n']}/{b['expected']} | "
                f"{'yes' if r['counter_marker_fire'] else 'no'} | {cov} |")
    lines += ["", "## Question coverage sets", ""]
    for q in record["questions"]:
        lines.append(
            f"- `{q['slug']}`: counter reach languages "
            f"`{q['counter_language_coverage'] or 'none'}`; marker-fire languages "
            f"`{q['counter_marker_language_coverage'] or 'none'}`; partial="
            f"**{q['question_partial']}**; raw union {q['raw_union_reach']}/"
            f"{len(q['known_counter_ids'])} vs accepted 40111496300 "
            f"{q['accepted_40111496300_known_counter_reach']} — "
            f"{q['raw_union_disclosure']}")
    lines += [
        "",
        "## Controls",
        "",
    ]
    for name, c in record["controls"].items():
        lines.append(f"- `{name}`: **{'PASS' if c['passed'] else 'FAIL'}** "
                     f"(expected {c['expected']})")
    lines += [
        "",
        "## Claim ceiling",
        "",
        record["claim_ceiling"],
        "",
        f"Machine record: `results/evaluation/multilingual_counter_recall/{record['run_id']}.json`",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--out-dir", default=None,
                    help="scratch runs MUST override this")
    ap.add_argument("--report-dir", default=None,
                    help="scratch runs MUST override this")
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--cache", default=str(DEFAULT_CACHE))
    args = ap.parse_args(argv)
    run_id = args.run_id or os.environ.get("GITHUB_RUN_ID", "local")
    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT_DIR
    report_dir = Path(args.report_dir) if args.report_dir else DEFAULT_REPORT_DIR

    record = evaluate(str(run_id), Path(args.spec), Path(args.cache))
    out_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{run_id}.json").write_text(
        json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8")
    report_name = f"MULTILINGUAL_COUNTER_RECALL_{run_id}.md"
    (report_dir / report_name).write_text(render_report(record) + "\n",
                                          encoding="utf-8")
    print(json.dumps({
        "verdict": record["verdict"],
        "exit_code": record["exit_code"],
        "falsification_proven": record["falsification_proven"],
        "controls_all_hold": record["controls_all_hold"],
        "questions_partial": record["questions_partial"],
        "coverage": {q["slug"]: q["counter_language_coverage"]
                     for q in record["questions"]},
    }, indent=1))
    return int(record["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
