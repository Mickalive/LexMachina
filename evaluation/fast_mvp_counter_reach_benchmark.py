"""LexMachina Evaluation — FAST-MVP COUNTER-AUTHORITY REACH benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_COUNTER_REACH_<run>_HYPOTHESIS_V1.json`` and this
instrument are committed BEFORE the first claim-bearing execution; the freeze
record pins both digests. Nothing here edits the frozen retrieval spec, the
accepted test file, any bar, rubric or verdict contract.

Question (new, not a re-derivation of the shipped-reranker retention bench)
---------------------------------------------------------------------------
On the SAME frozen 4-question x 2-channel x 3-language cached OpenCaseLaw
population, does the frozen explicit counter-intent query plan ADD frozen
known contrary/limiting authority beyond the plain natural-language baseline
top-k, and does the SHIPPED product reranker hide a returned known counter
authority on the natural-language baseline cells?

What is measured (all offline, from the frozen cache)
-----------------------------------------------------
* ``present`` / ``reach`` per channel cell against the frozen known-counter ids;
* per-question union ``baseline_reach_union`` vs ``counter_reach_union``;
* ``incremental_reach`` = counter_reach_union - baseline_reach_union;
* ``baseline_hidden`` = baseline_present_union - baseline_reach_union;
* ``reranker_baseline_counter_buried`` = input top-k reach - shipped top-k reach
  on the baseline (natural-language) cells.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  PRODUCT_FALSIFIED_RERANKER_HIDES_BASELINE_COUNTER_AUTHORITY (exit 1)
  COUNTER_PASS_FALSIFIED_UNDERPERFORMS_BASELINE (exit 1)
  COUNTER_PASS_FALSIFIED_NO_INCREMENTAL_REACH (exit 1)
  COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS (exit 0)

Reuse: ``replay_cells``/``presence_index``/``rank_of``/``hits_at``/``gt_for``
and the shipped-reranker composition helpers are imported from the accepted
FAST-MVP modules; the frozen spec, cache and accepted multilingual/provenance
suite are not modified.

Exit codes: 0 valid benchmark, no falsification | 1 falsified |
            2 NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    DEFAULT_MOUNTS,
    hits_at,
    mount_head,
    numeric_environment,
    presence_index,
    replay_cells,
    resolve_product_root,
    sha256_file,
    utc_now,
)
from evaluation.fast_mvp_shipping_reranker_recall_benchmark import (  # noqa: E402
    build_product_decisions,
    rerank_order,
)

SCHEMA = "lex-evaluation-fast-mvp-counter-reach-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_REACH_47238138383_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "f2c93d27a14ec605782a7036fb8140a27ebe3dfc02df3b8afe5973bd803ed816")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_REACH_47238138383_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"

K_PRIMARY = 20
K_SECONDARY = 10

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20. It measures (a) whether the frozen explicit counter-intent "
    "query plan adds known contrary/limiting authority beyond the frozen plain "
    "natural-language baseline plan, and (b) whether the shipped product reranker "
    "hides a returned known counter authority on baseline cells. It does NOT measure "
    "the product's live adversarial implementation, absolute retrieval quality, label "
    "soundness, jurist utility, serving readiness, or any live network property "
    "(network_calls=0). It edits no frozen bar/rubric/threshold/predicate/verdict "
    "contract and issues no serve verdict."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pure metric helpers (unit-testable without the product)
# --------------------------------------------------------------------------- #

def reach_and_present(counter_ids: list[str], rows: list[dict],
                      order: list[int], k: int) -> tuple[set[str], set[str]]:
    """Return (reached_ids, present_ids) for one ordering of one cell."""
    index = presence_index(rows)
    hits, ranks = hits_at(counter_ids, index, order, k)
    del hits
    reached = {gid for gid, r in ranks.items() if r is not None and r < k}
    present = {gid for gid in counter_ids if index.get(frozen.alnum_core(gid))}
    return reached, present


def union_of(sets: list[set[str]]) -> set[str]:
    out: set[str] = set()
    for s in sets:
        out |= set(s)
    return out


def decide_verdict(*, vacuous: bool, any_reranker_buried: bool,
                   any_underperform: bool, no_incremental: bool) -> tuple[str, int]:
    """Pure frozen precedence rule. Never returns a pass for a vacuous run."""
    if vacuous:
        return "NOT_MEASURED_VACUOUS", EXIT_NOT_MEASURED
    if any_reranker_buried:
        return ("PRODUCT_FALSIFIED_RERANKER_HIDES_BASELINE_COUNTER_AUTHORITY",
                EXIT_FALSIFIED)
    if any_underperform:
        return "COUNTER_PASS_FALSIFIED_UNDERPERFORMS_BASELINE", EXIT_FALSIFIED
    if no_incremental:
        return "COUNTER_PASS_FALSIFIED_NO_INCREMENTAL_REACH", EXIT_FALSIFIED
    return "COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS", EXIT_OK


def _gate(name: str, passed: bool, detail: str, **measured: Any) -> dict:
    return {"gate": name, "passed": bool(passed), "detail": detail,
            "measured": measured}


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #

def run(run_id: str, out: Path | None, mount_arg: str | None,
        repo: Path) -> tuple[int, dict]:
    hyp_path = repo / HYPOTHESIS_RELPATH
    freeze_path = repo / FREEZE_RELPATH
    spec_path = repo / SPEC_RELPATH
    cache_dir = repo / CACHE_RELDIR

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": "python -m evaluation.fast_mvp_counter_reach_benchmark",
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "no_new_thresholds": True,
        "no_universal_174k_benchmarks": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "owner_decision_required": False,
        "claim_ceiling": CLAIM_CEILING,
        "numeric_environment": numeric_environment(),
        "controls": [], "cells": [], "questions": [],
        "rehash_before_execution": {}, "rehash_after_execution": {},
    }

    # ---- freeze/pin check --------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
    except OSError as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"pin file unreadable: {exc}"
        return EXIT_NOT_MEASURED, record

    record["rehash_before_execution"] = {
        "hypothesis_sha256": hyp_sha, "spec_sha256": spec_sha,
        "hypothesis_matches_freeze_pin": hyp_sha == HYPOTHESIS_SHA256,
        "spec_matches_pin": spec_sha == SPEC_SHA256,
        "freeze_record_present": freeze_path.is_file(),
    }
    if not record["rehash_before_execution"]["hypothesis_matches_freeze_pin"]:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = "hypothesis digest drifted from the freeze pin"
        return EXIT_NOT_MEASURED, record

    # ---- C1 frozen spec ------------------------------------------------ #
    try:
        spec = frozen.load_frozen()
        c1 = _gate("C1_frozen_spec_digest", True,
                   "frozen.load_frozen() accepted the spec and the on-disk sha "
                   "matches the pre-execution pin",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)
    except Exception as exc:
        spec = None
        c1 = _gate("C1_frozen_spec_digest", False,
                   f"spec digest/load failure: {exc}",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)

    # ---- product mount (shipped reranker) ------------------------------ #
    mount = resolve_product_root(mount_arg)
    rerank = None
    if mount is None:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = (
            "product.query.relevance.rerank_product_bundle not importable: no "
            f"product mount found (env LEX_PRODUCT_ROOT, --product-root, "
            f"{DEFAULT_MOUNTS}, cwd)")
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record
    sys.path.insert(0, str(mount))
    try:
        from product.query.relevance import rerank_product_bundle  # type: ignore
        rerank = rerank_product_bundle
        product_import_error = None
    except Exception as exc:
        product_import_error = f"{type(exc).__name__}: {exc}"
    record["product_mount"] = str(mount)
    record["product_mount_head"] = mount_head(mount)
    record["product_import_error"] = product_import_error
    if product_import_error:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"product import failed: {product_import_error}"
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record

    # ---- offline replay ------------------------------------------------ #
    try:
        cells, replay_meta = replay_cells(spec, cache_dir)
    except Exception as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"offline replay failed: {type(exc).__name__}: {exc}"
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record
    record["replay"] = replay_meta

    by_key = {c["query_key"]: c for c in cells}
    questions = {q["slug"]: q for q in spec["questions"]}

    # C2 cache rehash + alignment
    c2_bad = [c["query_key"] for c in cells
              if c["status"] != 200 or not c["from_cache"]
              or c["cache_body_rehash"] != c["raw_sha256"]
              or c["cache_body_sha256_field"] != c["raw_sha256"]
              or not c["rows_aligned"]]
    c2 = _gate("C2_cache_raw_sha_rehash", not c2_bad,
               "" if not c2_bad else
               f"cache/re-hash/alignment mismatch in cells: {c2_bad}",
               n_cells=len(cells), offenders=c2_bad)

    # second replay for determinism
    cells_b, _ = replay_cells(spec, cache_dir)
    c4_replay = all(
        [r["decision_id"] for r in a["rows"]] ==
        [r["decision_id"] for r in b["rows"]]
        for a, b in zip(cells, cells_b))

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        per_lang: dict[str, Any] = {}
        base_reach_sets, base_present_sets = [], []
        ctr_reach_sets, ctr_present_sets = [], []
        reranker_buried_by_lang: dict[str, list[str]] = {}

        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]

            b_order = list(range(len(bcell["rows"])))
            c_order = list(range(len(ccell["rows"])))
            b_reach, b_present = reach_and_present(counter_ids, bcell["rows"],
                                                   b_order, K_PRIMARY)
            c_reach, c_present = reach_and_present(counter_ids, ccell["rows"],
                                                   c_order, K_PRIMARY)
            b_reach10, _ = reach_and_present(counter_ids, bcell["rows"],
                                             b_order, K_SECONDARY)
            c_reach10, _ = reach_and_present(counter_ids, ccell["rows"],
                                             c_order, K_SECONDARY)

            # shipped reranker on the natural-language baseline cell
            p_order, p_ids, prov = rerank_order(rerank, bcell)
            _, p_ids_b, _ = rerank_order(rerank, bcell)
            reranker_deterministic = reranker_deterministic and (p_ids == p_ids_b)
            p_reach, _ = reach_and_present(counter_ids, bcell["rows"],
                                           p_order, K_PRIMARY)
            buried = sorted(b_reach - p_reach)
            reranker_buried_by_lang[lang] = buried

            any_present = any_present or bool(b_present or c_present)
            base_reach_sets.append(b_reach)
            base_present_sets.append(b_present)
            ctr_reach_sets.append(c_reach)
            ctr_present_sets.append(c_present)

            per_lang[lang] = {
                "baseline_cell": bkey,
                "counter_cell": ckey,
                "baseline_reached_k20": sorted(b_reach),
                "baseline_present": sorted(b_present),
                "counter_reached_k20": sorted(c_reach),
                "counter_present": sorted(c_present),
                "baseline_reached_k10_reported_only": sorted(b_reach10),
                "counter_reached_k10_reported_only": sorted(c_reach10),
                "baseline_reranked_reached_k20": sorted(p_reach),
                "reranker_baseline_counter_buried": buried,
                "reranker_method": prov.get("method"),
                "n_rows_baseline": len(bcell["rows"]),
                "n_rows_counter": len(ccell["rows"]),
                "baseline_raw_sha256": bcell["raw_sha256"],
                "counter_raw_sha256": ccell["raw_sha256"],
            }

            cell_records.append({
                "query_key": bkey, "slug": slug, "channel": "baseline",
                "language": lang, "n_rows": len(bcell["rows"]),
                "counter_gt_ids": counter_ids,
                "reached_k20": sorted(b_reach),
                "present": sorted(b_present),
                "reranked_reached_k20": sorted(p_reach),
                "reranker_buried": buried,
            })
            cell_records.append({
                "query_key": ckey, "slug": slug, "channel": "counter",
                "language": lang, "n_rows": len(ccell["rows"]),
                "counter_gt_ids": counter_ids,
                "reached_k20": sorted(c_reach),
                "present": sorted(c_present),
                "reranked_reached_k20": None,
                "reranker_buried": None,
            })

        base_reach_union = union_of(base_reach_sets)
        base_present_union = union_of(base_present_sets)
        ctr_reach_union = union_of(ctr_reach_sets)
        ctr_present_union = union_of(ctr_present_sets)
        incremental = sorted(ctr_reach_union - base_reach_union)
        baseline_hidden = sorted(base_present_union - base_reach_union)
        reranker_buried_union = sorted(
            union_of([set(v) for v in reranker_buried_by_lang.values()]))

        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "baseline_reach_union": sorted(base_reach_union),
            "counter_reach_union": sorted(ctr_reach_union),
            "baseline_present_union": sorted(base_present_union),
            "counter_present_union": sorted(ctr_present_union),
            "incremental_reach": incremental,
            "baseline_hidden": baseline_hidden,
            "reranker_baseline_counter_buried_union": reranker_buried_union,
            "reranker_baseline_counter_buried_by_language": reranker_buried_by_lang,
            "counter_reach_not_less_than_baseline":
                len(ctr_reach_union) >= len(base_reach_union),
            "counts": {
                "baseline_reach": len(base_reach_union),
                "counter_reach": len(ctr_reach_union),
                "baseline_present": len(base_present_union),
                "counter_present": len(ctr_present_union),
                "incremental": len(incremental),
                "baseline_hidden": len(baseline_hidden),
                "reranker_buried": len(reranker_buried_union),
            },
            "per_language": per_lang,
        })

    record["cells"] = cell_records
    record["questions"] = question_records

    # ---- controls ------------------------------------------------------ #
    record["controls"].append(c1)
    record["controls"].append(c2)

    known_total = sum(len(q.get("known_counter_ids") or [])
                      for q in questions.values())
    c3 = _gate("C3_non_vacuity", any_present,
               "" if any_present else
               "zero frozen known-counter ids are present in the 24 cached cells",
               n_known_counter_ids=known_total, n_questions=len(question_records))
    record["controls"].append(c3)

    c4 = _gate("C4_determinism", c4_replay and reranker_deterministic,
               "" if (c4_replay and reranker_deterministic) else
               "two replays and/or two reranker executions disagreed",
               replay_identical=c4_replay,
               reranker_identical=reranker_deterministic)
    record["controls"].append(c4)

    accepted_record = [{"slug": c["slug"], "status": c["status"],
                        "rows": c["rows"], "query_key": c["query_key"],
                        "language": c["language"]} for c in cells]
    src_gates = [gates.source_rows_valid(q, accepted_record)
                 for q in questions.values()]
    c5_ok = all(g["passed"] for g in src_gates)
    record["controls"].append(_gate(
        "C5_source_validity_blocking", c5_ok,
        "" if c5_ok else "accepted source_rows_valid predicate failed",
        source_gates=[g["gate"] for g in src_gates],
        offenders=[g for g in src_gates if not g["passed"]][:6]))

    c6_ok = all(c["from_cache"] for c in cells) and record["network_calls"] == 0
    record["controls"].append(_gate(
        "C6_offline_no_network", c6_ok,
        "" if c6_ok else "a cell was not served from the offline cache",
        n_cells=len(cells), n_from_cache=sum(1 for c in cells if c["from_cache"])))

    # C9 metric liveness: empty order = 0; present-first oracle reaches every
    # present id (union) for each channel.
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        bkeys = [f"baseline:{slug}:{lang}" for lang in frozen.LANGUAGES]
        ckeys = [f"counter:{slug}:{lang}" for lang in frozen.LANGUAGES]
        cids = [str(c["id"]) for c in questions[slug].get("known_counter_ids") or []]
        for keyset, channel in ((bkeys, "baseline"), (ckeys, "counter")):
            present_union, oracle_union = set(), set()
            empty_ok = True
            for key in keyset:
                cell = by_key[key]
                rows = cell["rows"]
                empty_reach, _ = reach_and_present(cids, rows, [], K_PRIMARY)
                if empty_reach:
                    empty_ok = False
                # oracle: present-carrying rows first
                cores = {frozen.alnum_core(g) for g in cids}
                present_idx = [i for i, r in enumerate(rows)
                               if cores & gates.row_cores(r)]
                absent_idx = [i for i in range(len(rows)) if i not in set(present_idx)]
                o_reach, o_present = reach_and_present(
                    cids, rows, present_idx + absent_idx, K_PRIMARY)
                oracle_union |= o_reach
                present_union |= o_present
            if not empty_ok or oracle_union != present_union:
                c9_bad.append(f"{channel}:{slug}")
    record["controls"].append(_gate(
        "C9_metric_liveness", not c9_bad,
        "" if not c9_bad else f"empty/oracle liveness failed for {c9_bad}",
        offenders=c9_bad))

    # ---- reported-only duplicates -------------------------------------- #
    dup_gates = [gates.unique_ids(q, accepted_record)
                 for q in questions.values()]
    dup_ok = all(g["passed"] for g in dup_gates)
    record["controls"].append(_gate(
        "C8_duplicates_reported_only", dup_ok,
        "REPORTED_ONLY: duplicate alnum-core ids are a known property of this "
        "frozen cache and affect both channels equally; they cannot favour one "
        "channel in a relative reach claim",
        duplicate_gates=dup_gates, reported_only=True))

    # ---- pins after ---------------------------------------------------- #
    record["rehash_after_execution"] = {
        "spec_sha256": sha256_file(spec_path),
        "hypothesis_sha256": sha256_file(hyp_path),
        "spec_unchanged": sha256_file(spec_path) == SPEC_SHA256,
        "hypothesis_unchanged": sha256_file(hyp_path) == HYPOTHESIS_SHA256,
        "product_mount_head_after": mount_head(mount),
    }
    pins_ok = (record["rehash_after_execution"]["spec_unchanged"]
               and record["rehash_after_execution"]["hypothesis_unchanged"]
               and record["rehash_after_execution"]["product_mount_head_after"]
               == record["product_mount_head"])
    record["controls"].append(_gate(
        "C7_pins_before_after", pins_ok,
        "" if pins_ok else "a pinned file or the product mount head moved during "
                           "the run",
        before=record["rehash_before_execution"],
        after=record["rehash_after_execution"]))

    # ---- claim / verdict ----------------------------------------------- #
    any_reranker_buried = any(
        q["reranker_baseline_counter_buried_union"] for q in question_records)
    any_underperform = any(
        not q["counter_reach_not_less_than_baseline"] for q in question_records)
    no_incremental = all(not q["incremental_reach"] for q in question_records)
    vacuous = not any_present

    record["claim"] = {
        "rule": "verdict precedence: vacuous -> reranker-hides-baseline-counter -> "
                "counter-underperforms-baseline -> counter-no-incremental-reach -> "
                "counter-adds-incremental-reach-no-reranker-loss",
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "any_known_counter_present": any_present,
        "any_reranker_buried_baseline_counter": any_reranker_buried,
        "any_question_counter_underperforms_baseline": any_underperform,
        "no_incremental_reach_on_any_question": no_incremental,
        "incremental_reach_by_question":
            {q["slug"]: q["incremental_reach"] for q in question_records},
        "baseline_hidden_by_question":
            {q["slug"]: q["baseline_hidden"] for q in question_records},
    }

    controls_ok = (c1["passed"] and c2["passed"] and c3["passed"]
                   and c4["passed"] and c5_ok and c6_ok and not c9_bad and pins_ok)
    if not controls_ok:
        failed = [c["gate"] for c in record["controls"]
                  if c["gate"].startswith("C") and c["passed"] is False]
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    else:
        verdict, code = decide_verdict(
            vacuous=vacuous, any_reranker_buried=any_reranker_buried,
            any_underperform=any_underperform, no_incremental=no_incremental)
        record["verdict"] = verdict
        record["exit_code"] = code
        record["failed_controls"] = []

    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(
        1 for c in record["controls"] if c["passed"] is True)
    record["no_174k_benchmark_rerun"] = True
    return record["exit_code"], record


def _emit(out: Path | None, record: dict) -> None:
    payload = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=False)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
    print(payload)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--product-root", default=None)
    ap.add_argument("--repo", type=Path, default=REPO_ROOT)
    args = ap.parse_args(argv)
    code, record = run(args.run_id, args.out, args.product_root, args.repo)
    _emit(args.out, record)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
