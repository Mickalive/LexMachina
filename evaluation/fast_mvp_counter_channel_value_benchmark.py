"""LexMachina Evaluation — FAST-MVP COUNTER-CHANNEL VALUE benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_<run>_HYPOTHESIS_V1.json`` and this
instrument are committed BEFORE the first claim-bearing execution; the freeze
record pins both digests. Nothing here edits the frozen retrieval spec, the
accepted test file, any bar, rubric or verdict contract.

Question (new, not a re-derivation of either closed half)
---------------------------------------------------------
The FAST-MVP program has measured two separate halves and never their
product-facing composition:

* ``47238138383`` measured the frozen counter-intent plan's reach in the INPUT
  order and applied the shipped reranker only to BASELINE cells.
* ``47065210832`` applied the shipped reranker to counter cells, but only as
  per-cell retention; it did not measure the counter channel's net reach
  against the baseline channel under the shipped reranker.

On the SAME frozen 4-question x 2-channel x 3-language cached OpenCaseLaw
population, this benchmark applies the SHIPPED product reranker to BOTH
channels and asks: after reranking, does the counter channel still reach more
frozen known contrary/limiting authority than the plain baseline channel on the
same question? It also reports how much of the input-order increment the
reranker erodes.

What is measured (all offline, from the frozen cache)
-----------------------------------------------------
* ``present`` / ``reach`` per cell under the INPUT and SHIPPED PRODUCT orders;
* per question per channel: union of reached ids over fr/de/it;
* ``incremental_reach_input`` = counter_input_union - baseline_input_union
  (reported-only consistency echo);
* ``incremental_reach_product`` = counter_product_union - baseline_product_union
  (the verdict basis);
* ``erosion`` = |incremental_reach_input| - |incremental_reach_product|
  (reported-only);
* the named prior-loss cell anchor (CAPH input/product ranks, reported only).

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  PRODUCT_FALSIFIED_COUNTER_UNDERPERFORMS_BASELINE_AFTER_RERANK (exit 1)
  COUNTER_CHANNEL_FALSIFIED_NO_NET_ADVANTAGE_AFTER_RERANK (exit 1)
  COUNTER_CHANNEL_ADDS_NET_REACH_AFTER_SHIPPED_RERANK (exit 0)

Reuse: ``replay_cells``/``presence_index``/``hits_at``/``resolve_product_root``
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

SCHEMA = "lex-evaluation-fast-mvp-counter-channel-value-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "68439ba891513054f8e39bc5189c412db67b57eb7e828f5656d16f1fac6e4336")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_CHANNEL_VALUE_47280734286_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
ANCHOR_CELL = "counter:petty-theft-dismissal:fr"
ANCHOR_ID = "ge_gerichte_CAPH_107_2004"

K_PRIMARY = 20
K_SECONDARY = 10

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20. It measures whether the frozen explicit counter-intent "
    "query plan, AFTER the shipped product reranker is applied to both channels, "
    "reaches more frozen known contrary/limiting authority than the frozen plain "
    "natural-language baseline plan on the same question, and how much of the "
    "input-order increment the reranker erodes. It does NOT measure absolute "
    "retrieval quality, absolute recall, the product's live/adversarial "
    "implementation, answer correctness, label soundness, jurist utility, serving "
    "readiness, cluster/visual utility, or any live network property "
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
    _hits, ranks = hits_at(counter_ids, index, order, k)
    reached = {gid for gid, r in ranks.items() if r is not None and r < k}
    present = {gid for gid in counter_ids if index.get(frozen.alnum_core(gid))}
    return reached, present


def union_of(sets: list[set[str]]) -> set[str]:
    out: set[str] = set()
    for s in sets:
        out |= set(s)
    return out


def decide_verdict(*, vacuous: bool, any_underperform: bool,
                   no_net_advantage: bool) -> tuple[str, int]:
    """Pure frozen precedence rule. Never returns a pass for a vacuous run."""
    if vacuous:
        return "NOT_MEASURED_VACUOUS", EXIT_NOT_MEASURED
    if any_underperform:
        return ("PRODUCT_FALSIFIED_COUNTER_UNDERPERFORMS_BASELINE_AFTER_RERANK",
                EXIT_FALSIFIED)
    if no_net_advantage:
        return "COUNTER_CHANNEL_FALSIFIED_NO_NET_ADVANTAGE_AFTER_RERANK", \
            EXIT_FALSIFIED
    return "COUNTER_CHANNEL_ADDS_NET_REACH_AFTER_SHIPPED_RERANK", EXIT_OK


def _gate(name: str, passed: bool | None, detail: str, **measured: Any) -> dict:
    return {"gate": name, "passed": passed, "detail": detail,
            "measured": measured}


def _manifest_sha256(cache_dir: Path) -> tuple[str, int]:
    files = sorted(p for p in cache_dir.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p.relative_to(cache_dir)).encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest(), len(files)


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
        "entry_point": "python -m evaluation.fast_mvp_counter_channel_value_benchmark",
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
        "controls": [], "cells": [], "questions": [], "anchor": {},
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

    manifest_sha, manifest_n = _manifest_sha256(cache_dir)
    record["cache_manifest"] = {
        "path": CACHE_RELDIR, "n_files": manifest_n,
        "manifest_sha256": manifest_sha,
        "matches_freeze_pin": manifest_sha == CACHE_MANIFEST_SHA256,
    }

    by_key = {c["query_key"]: c for c in cells}
    questions = {q["slug"]: q for q in spec["questions"]}

    # C2 cache rehash + alignment
    c2_bad = [c["query_key"] for c in cells
              if c["status"] != 200 or not c["from_cache"]
              or c["cache_body_rehash"] != c["raw_sha256"]
              or c["cache_body_sha256_field"] != c["raw_sha256"]
              or not c["rows_aligned"]]
    c2 = _gate("C2_cache_raw_sha_rehash",
               not c2_bad and manifest_sha == CACHE_MANIFEST_SHA256,
               "" if not c2_bad else
               f"cache/re-hash/alignment mismatch in cells: {c2_bad}",
               n_cells=len(cells), offenders=c2_bad,
               manifest_matches_freeze_pin=manifest_sha == CACHE_MANIFEST_SHA256)

    # second replay for determinism
    cells_b, _ = replay_cells(spec, cache_dir)
    c4_replay = all(
        [r["decision_id"] for r in a["rows"]] ==
        [r["decision_id"] for r in b["rows"]]
        for a, b in zip(cells, cells_b))

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    any_present_counter = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        per_lang: dict[str, Any] = {}
        base_in_sets, base_prod_sets = [], []
        ctr_in_sets, ctr_prod_sets = [], []

        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]

            cell_out: dict[str, Any] = {}
            for channel, cell in (("baseline", bcell), ("counter", ccell)):
                in_order = list(range(len(cell["rows"])))
                p_order, p_ids, prov = rerank_order(rerank, cell)
                _p_order_b, p_ids_b, _ = rerank_order(rerank, cell)
                reranker_deterministic = reranker_deterministic and (p_ids == p_ids_b)

                in_reach, present = reach_and_present(
                    counter_ids, cell["rows"], in_order, K_PRIMARY)
                prod_reach, _ = reach_and_present(
                    counter_ids, cell["rows"], p_order, K_PRIMARY)
                in_reach10, _ = reach_and_present(
                    counter_ids, cell["rows"], in_order, K_SECONDARY)
                prod_reach10, _ = reach_and_present(
                    counter_ids, cell["rows"], p_order, K_SECONDARY)

                if channel == "counter":
                    any_present_counter = any_present_counter or bool(present)

                cell_out[channel] = {
                    "query_key": cell["query_key"],
                    "n_rows": len(cell["rows"]),
                    "n_rows_reranked": len(p_order),
                    "raw_sha256": cell["raw_sha256"],
                    "known_counter_ids": counter_ids,
                    "present": sorted(present),
                    "input_reached_k20": sorted(in_reach),
                    "product_reached_k20": sorted(prod_reach),
                    "input_reached_k10_reported_only": sorted(in_reach10),
                    "product_reached_k10_reported_only": sorted(prod_reach10),
                    "product_rerank_method": prov.get("method"),
                    "product_rerank_remote_head_recall": prov.get(
                        "remote_head_recall"),
                    "input_minus_product": sorted(in_reach - prod_reach),
                    "product_minus_input": sorted(prod_reach - in_reach),
                }
                cell_records.append({
                    "query_key": cell["query_key"], "slug": slug,
                    "channel": channel, "language": lang,
                    "n_rows": len(cell["rows"]),
                    "present": sorted(present),
                    "input_reached_k20": sorted(in_reach),
                    "product_reached_k20": sorted(prod_reach),
                    "input_minus_product": sorted(in_reach - prod_reach),
                    "product_minus_input": sorted(prod_reach - in_reach),
                })

                if cell["query_key"] == ANCHOR_CELL:
                    anchor_records.append({
                        "query_key": cell["query_key"],
                        "channel": channel,
                        "anchor_id": ANCHOR_ID,
                        "present": bool(present),
                        "input_rank": _rank(counter_ids, cell["rows"],
                                            in_order, ANCHOR_ID),
                        "product_rank": _rank(counter_ids, cell["rows"],
                                              p_order, ANCHOR_ID),
                    })

            per_lang[lang] = {
                "baseline": cell_out["baseline"],
                "counter": cell_out["counter"],
            }
            base_in_sets.append(set(cell_out["baseline"]["input_reached_k20"]))
            base_prod_sets.append(set(cell_out["baseline"]["product_reached_k20"]))
            ctr_in_sets.append(set(cell_out["counter"]["input_reached_k20"]))
            ctr_prod_sets.append(set(cell_out["counter"]["product_reached_k20"]))

        base_in_union = union_of(base_in_sets)
        base_prod_union = union_of(base_prod_sets)
        ctr_in_union = union_of(ctr_in_sets)
        ctr_prod_union = union_of(ctr_prod_sets)
        inc_in = sorted(ctr_in_union - base_in_union)
        inc_prod = sorted(ctr_prod_union - base_prod_union)

        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "baseline_input_reach_union": sorted(base_in_union),
            "counter_input_reach_union": sorted(ctr_in_union),
            "baseline_product_reach_union": sorted(base_prod_union),
            "counter_product_reach_union": sorted(ctr_prod_union),
            "incremental_reach_input_reported_only": inc_in,
            "incremental_reach_product": inc_prod,
            "erosion_reported_only":
                len(inc_in) - len(inc_prod),
            "counts": {
                "baseline_input_reach": len(base_in_union),
                "counter_input_reach": len(ctr_in_union),
                "baseline_product_reach": len(base_prod_union),
                "counter_product_reach": len(ctr_prod_union),
                "incremental_input": len(inc_in),
                "incremental_product": len(inc_prod),
            },
            "counter_product_not_less_than_baseline":
                len(ctr_prod_union) >= len(base_prod_union),
            "per_language": per_lang,
        })

    record["cells"] = cell_records
    record["questions"] = question_records

    # ---- controls ------------------------------------------------------ #
    record["controls"].append(c1)
    record["controls"].append(c2)

    known_total = sum(len(q.get("known_counter_ids") or [])
                      for q in questions.values())
    c3 = _gate("C3_non_vacuity_counter_channel", any_present_counter,
               "" if any_present_counter else
               "zero frozen known-counter ids are present in the counter cells",
               n_known_counter_ids=known_total,
               n_questions=len(question_records))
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
        cids = [str(c["id"]) for c in questions[slug].get("known_counter_ids") or []]
        for channel in ("baseline", "counter"):
            keyset = [f"{channel}:{slug}:{lang}" for lang in frozen.LANGUAGES]
            present_union, oracle_union = set(), set()
            empty_ok = True
            for key in keyset:
                cell = by_key[key]
                rows = cell["rows"]
                empty_reach, _ = reach_and_present(cids, rows, [], K_PRIMARY)
                if empty_reach:
                    empty_ok = False
                cores = {frozen.alnum_core(g) for g in cids}
                present_idx = [i for i, r in enumerate(rows)
                               if cores & gates.row_cores(r)]
                present_set = set(present_idx)
                absent_idx = [i for i in range(len(rows))
                              if i not in present_set]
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

    # C10 anchor presence (environment consistency only; ranks reported)
    anchor_counter = [a for a in anchor_records
                      if a["query_key"] == ANCHOR_CELL and a["channel"] == "counter"]
    anchor_present = bool(anchor_counter) and bool(anchor_counter[0]["present"])
    record["anchor"] = {
        "cell": ANCHOR_CELL,
        "id": ANCHOR_ID,
        "present": anchor_present,
        "records": anchor_records,
        "note": ("Presence anchors environment consistency; the input/product "
                 "ranks are reported and never gated, so a future FIX of this "
                 "loss is not misreported as an invalid run."),
    }
    record["controls"].append(_gate(
        "C10_named_anchor_presence", anchor_present,
        "" if anchor_present else
        f"{ANCHOR_ID} is absent from the frozen anchor cell {ANCHOR_CELL}",
        cell=ANCHOR_CELL, id=ANCHOR_ID,
        input_rank=(anchor_counter[0]["input_rank"] if anchor_counter else None),
        product_rank=(anchor_counter[0]["product_rank"] if anchor_counter else None)))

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
    any_underperform = any(
        not q["counter_product_not_less_than_baseline"] for q in question_records)
    no_net_advantage = all(
        not q["incremental_reach_product"] for q in question_records)
    vacuous = not any_present_counter

    record["claim"] = {
        "rule": "verdict precedence: vacuous -> counter-underperforms-baseline-"
                "after-rerank -> no-net-advantage-after-rerank -> counter-adds-"
                "net-reach-after-shipped-rerank",
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "any_known_counter_present_in_counter_cells": any_present_counter,
        "any_question_counter_product_underperforms_baseline": any_underperform,
        "no_net_advantage_on_any_question": no_net_advantage,
        "incremental_reach_product_by_question":
            {q["slug"]: q["incremental_reach_product"] for q in question_records},
        "incremental_reach_input_by_question_reported_only":
            {q["slug"]: q["incremental_reach_input_reported_only"]
             for q in question_records},
        "erosion_by_question_reported_only":
            {q["slug"]: q["erosion_reported_only"] for q in question_records},
        "product_reach_counts": {
            q["slug"]: {
                "baseline": q["counts"]["baseline_product_reach"],
                "counter": q["counts"]["counter_product_reach"],
            } for q in question_records},
    }

    blocking_controls = (
        c1["passed"] and c2["passed"] and c3["passed"] and c4["passed"]
        and c5_ok and c6_ok and not c9_bad and pins_ok and anchor_present)
    if not blocking_controls:
        failed = [c["gate"] for c in record["controls"]
                  if c["gate"].startswith("C") and c["passed"] is False]
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    else:
        verdict, code = decide_verdict(
            vacuous=vacuous, any_underperform=any_underperform,
            no_net_advantage=no_net_advantage)
        record["verdict"] = verdict
        record["exit_code"] = code
        record["failed_controls"] = []

    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(
        1 for c in record["controls"] if c["passed"] is True)
    record["no_174k_benchmark_rerun"] = True
    return record["exit_code"], record


def _rank(counter_ids: list[str], rows: list[dict], order: list[int],
          target: str) -> int | None:
    """Rank of a target id under an explicit order (None = not present)."""
    from evaluation.fast_mvp_retrieval_recall_benchmark import rank_of
    return rank_of(target, presence_index(rows), order)


def _emit(out: Path | None, record: dict) -> None:
    payload = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=False)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
    print(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--product-root", default=None)
    args = parser.parse_args(argv)
    code, record = run(str(args.run_id), args.out, args.product_root,
                       REPO_ROOT)
    _emit(args.out, record)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
