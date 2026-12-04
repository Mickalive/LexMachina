"""LexMachina Evaluation — FAST-MVP MERGED-BUNDLE COMPOSITION benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json``
and this instrument are committed BEFORE the first claim-bearing execution; the
freeze record pins both digests. Nothing here edits the frozen retrieval spec,
the accepted test file, any bar, rubric or verdict contract.

Question (the one composition the FAST-MVP program has never measured)
----------------------------------------------------------------------
The product serves a single bundle assembled from a broad retrieval pool with
explicit counter-intent candidates merged into it, then reranked once against
the user's natural-language question. The prior FAST-MVP cycles measured:

* ``47238138383`` the counter plan in the INPUT order;
* ``47065210832`` per-cell retention of the shipped reranker on the counter
  channel;
* ``47068475839`` the one surviving counter-cell loss;
* ``47280734286`` counter-only vs baseline-only product reach, each channel
  reranked with its OWN query.

None of them reranked a MERGED baseline+counter pool. This benchmark does.

On the SAME frozen 4-question x 2-channel x 3-language cached OpenCaseLaw
population, for each question+language it builds the merged pool (baseline rows
in return order, then every counter-only row by exact decision_id), then applies
the SHIPPED product reranker and asks:

  H1: does the product-facing merged composition (user-query rerank) still reach
      every known contrary/limiting authority that the dedicated counter channel
      reached alone (counter-query rerank)?   [MERGE BURY falsifier]
  H2: does the merged composition reach any known counter authority the
      baseline-only channel does not?          [NO NET VALUE falsifier]

The merged pool is an OFFLINE PROXY for the live product's multi-channel union,
not the live union itself.

What is measured (all offline, from the frozen cache)
-----------------------------------------------------
* per cell/arm: present, reaches at k=20 (primary) and k=10 (reported only);
* per question per arm: union of reached ids over fr/de/it;
* ``departed_from_counter_only`` = C - M (H1 basis);
* ``added_over_baseline``       = M - B (H2 basis);
* diagnostic decomposition (reported only):
    ``diagnostic_pool_merge_loss``  = C  - Mx (merge effect, counter query fixed)
    ``diagnostic_user_query_loss``  = Mx - M  (query effect, merged pool fixed)
  where Mx is the merged pool reranked with the counter query.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY (exit 1)
  COUNTER_CHANNEL_ADDS_NOTHING_AFTER_MERGE (exit 1)
  MERGED_BUNDLE_PRESERVES_COUNTER_AUTHORITY_AND_ADDS_NET_REACH (exit 0)

Reuse: ``replay_cells``/``presence_index``/``hits_at``/``resolve_product_root``/
``mount_head``/``numeric_environment`` and the shipped-reranker composition
helpers are imported from the accepted FAST-MVP modules; the frozen spec, cache
and accepted multilingual/provenance suite are not modified.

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

SCHEMA = "lex-evaluation-fast-mvp-merged-bundle-composition-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "582598572a8180b3511ce3a54ad8b1ef8be11eac19034686ac732f8f8a2da980")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1_1.json")
FREEZE_V1_RELPATH = (
    "evaluation/FAST_MVP_MERGED_BUNDLE_COMPOSITION_47292473016_FREEZE_V1.json")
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
    "population at k=20. It measures whether the shipped product reranker, applied "
    "to the frozen baseline pool with the frozen counter-intent candidates merged "
    "in and reranked against the user's natural-language question, preserves the "
    "frozen known contrary/limiting authority that the dedicated counter channel "
    "reached alone and adds any over the baseline-only channel. The merged pool is "
    "a frozen offline proxy for the live product's multi-channel union, NOT the "
    "live union itself. It does NOT measure absolute retrieval quality, absolute "
    "recall, the live/adversarial product implementation, answer correctness, "
    "label soundness, jurist utility, serving readiness, cluster/visual utility, "
    "or any live network property (network_calls=0). It edits no frozen "
    "bar/rubric/threshold/predicate/verdict contract and issues no serve verdict."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pure metric helpers (unit-testable without the product)
# --------------------------------------------------------------------------- #

def merge_rows(bcell: dict, ccell: dict) -> tuple[list[dict], list[dict], dict]:
    """Frozen merged-pool construction.

    Baseline rows in baseline return order, then counter-only rows (exact
    decision_id dedupe) in counter return order. Returns (rows, raw_docs, meta).
    """
    merged_rows: list[dict] = []
    merged_raws: list[dict] = []
    seen: set[str] = set()
    n_intersection = 0
    for raw, row in zip(bcell["raw_docs"], bcell["rows"]):
        did = str(row.get("decision_id") or "")
        merged_rows.append(row)
        merged_raws.append(raw)
        seen.add(did)
    for raw, row in zip(ccell["raw_docs"], ccell["rows"]):
        did = str(row.get("decision_id") or "")
        if did in seen:
            n_intersection += 1
            continue
        merged_rows.append(row)
        merged_raws.append(raw)
        seen.add(did)
    meta = {
        "n_baseline": len(bcell["rows"]),
        "n_counter": len(ccell["rows"]),
        "n_intersection": n_intersection,
        "n_merged": len(merged_rows),
        "n_counter_only": len(merged_rows) - len(bcell["rows"]),
        "dedupe_key": "exact_decision_id",
    }
    return merged_rows, merged_raws, meta


def merged_cell(bcell: dict, ccell: dict, *, query: str) -> tuple[dict, dict]:
    rows, raws, meta = merge_rows(bcell, ccell)
    cell = {
        "query_key": f"merged:{bcell['slug']}:{bcell['language']}",
        "channel": "merged",
        "slug": bcell["slug"],
        "language": bcell["language"],
        "query": query,
        "rows": rows,
        "raw_docs": raws,
        "merged_meta": meta,
    }
    return cell, meta


def input_order(cell: dict) -> list[int]:
    return list(range(len(cell["rows"])))


def reach_and_present(counter_ids: list[str], rows: list[dict],
                      order: list[int], k: int) -> tuple[set[str], set[str]]:
    """Return (reached_ids, present_ids) for one ordering of one pool."""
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


def decide_verdict(*, vacuous: bool, h1_falsified: bool,
                   no_net_advantage: bool) -> tuple[str, int]:
    """Pure frozen precedence rule. Never returns a pass for a vacuous run."""
    if vacuous:
        return "NOT_MEASURED_VACUOUS", EXIT_NOT_MEASURED
    if h1_falsified:
        return "MERGED_BUNDLE_BURIES_COUNTER_AUTHORITY", EXIT_FALSIFIED
    if no_net_advantage:
        return "COUNTER_CHANNEL_ADDS_NOTHING_AFTER_MERGE", EXIT_FALSIFIED
    return "MERGED_BUNDLE_PRESERVES_COUNTER_AUTHORITY_AND_ADDS_NET_REACH", EXIT_OK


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


def _rank(counter_ids: list[str], rows: list[dict], order: list[int],
          target: str) -> int | None:
    from evaluation.fast_mvp_retrieval_recall_benchmark import rank_of
    return rank_of(target, presence_index(rows), order)


def _arm_reach(counter_ids: list[str], cell: dict, rerank, *,
               arm: str, query_mode: str, k: int) -> dict:
    """Compute input and product reach for one arm at one k."""
    in_reach, present = reach_and_present(
        counter_ids, cell["rows"], input_order(cell), k)
    p_order, p_ids, prov = rerank_order(rerank, cell)
    prod_reach, _ = reach_and_present(
        counter_ids, cell["rows"], p_order, k)
    return {
        "arm": arm,
        "query_mode": query_mode,
        "query": cell["query"],
        "n_rows": len(cell["rows"]),
        "present": sorted(present),
        "input_reached": sorted(in_reach),
        "product_reached": sorted(prod_reach),
        "product_order": p_order,
        "product_id_order": p_ids,
        "product_rerank_method": prov.get("method"),
        "product_rerank_remote_head_recall": prov.get("remote_head_recall"),
        "input_minus_product": sorted(in_reach - prod_reach),
        "product_minus_input": sorted(prod_reach - in_reach),
    }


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
        "entry_point": (
            "python -m evaluation.fast_mvp_merged_bundle_composition_benchmark"),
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
        "merged_pool_is_offline_proxy": True,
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
    any_present_merged = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []
    c11_bad: list[str] = []
    merged_by_key: dict[str, dict] = {}

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        per_lang: dict[str, Any] = {}
        arm_in_sets: dict[str, list[set[str]]] = {
            "B_baseline_product": [], "C_counter_product": [],
            "M_merged_product_user_query": [],
            "Mx_merged_counter_query_reported_only": [],
        }
        arm_input_sets: dict[str, list[set[str]]] = {
            "B_baseline_input": [], "C_counter_input": [],
            "M_merged_input": [],
        }
        arm_k10_sets: dict[str, list[set[str]]] = {
            "B_baseline_product": [], "C_counter_product": [],
            "M_merged_product_user_query": [],
            "Mx_merged_counter_query_reported_only": [],
        }

        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]
            mcell_user, merge_meta = merged_cell(
                bcell, ccell, query=bcell["query"])
            mcell_counter, _ = merged_cell(
                bcell, ccell, query=ccell["query"])
            merged_by_key[mcell_user["query_key"]] = mcell_user

            # C11 construction validity (per question+language)
            exp_n = (merge_meta["n_baseline"] + merge_meta["n_counter"]
                     - merge_meta["n_intersection"])
            c11_ok = (
                merge_meta["n_merged"] == exp_n
                and len(mcell_user["rows"]) == len(mcell_user["raw_docs"])
                and all(str(r.get("decision_id") or "") for r in mcell_user["rows"])
                and len({str(r.get("decision_id")) for r in mcell_user["rows"]})
                == len(mcell_user["rows"])
                and [str(r.get("decision_id")) for r in mcell_user["rows"]]
                == [str(r.get("decision_id")) for r in bcell["rows"]]
                + [str(r.get("decision_id")) for r in ccell["rows"]
                   if str(r.get("decision_id")) not in
                   {str(x.get("decision_id")) for x in bcell["rows"]}]
            )
            if not c11_ok:
                c11_bad.append(f"merged:{slug}:{lang}")

            arms = {
                "B_baseline_product": (bcell, "user"),
                "C_counter_product": (ccell, "counter"),
                "M_merged_product_user_query": (mcell_user, "user"),
                "Mx_merged_counter_query_reported_only": (mcell_counter, "counter"),
            }
            lang_out: dict[str, Any] = {
                "merged_meta": merge_meta,
                "construction_valid": c11_ok,
            }
            for arm_name, (cell, qmode) in arms.items():
                out = _arm_reach(counter_ids, cell, rerank, arm=arm_name,
                                 query_mode=qmode, k=K_PRIMARY)
                _o_b, ids_b, _ = rerank_order(rerank, cell)
                reranker_deterministic = (
                    reranker_deterministic and out["product_id_order"] == ids_b)
                arm_in_sets[arm_name].append(set(out["product_reached"]))
                in_reach, _present = reach_and_present(
                    counter_ids, cell["rows"], input_order(cell), K_PRIMARY)
                if arm_name in ("B_baseline_product",):
                    arm_input_sets["B_baseline_input"].append(set(in_reach))
                if arm_name in ("C_counter_product",):
                    arm_input_sets["C_counter_input"].append(set(in_reach))
                if arm_name in ("M_merged_product_user_query",):
                    arm_input_sets["M_merged_input"].append(set(in_reach))
                k10_reach, _ = reach_and_present(
                    counter_ids, cell["rows"], out["product_id_order"], K_SECONDARY)
                arm_k10_sets[arm_name].append(set(k10_reach))
                if arm_name == "M_merged_product_user_query":
                    any_present_merged = (
                        any_present_merged or bool(out["present"]))
                lang_out[arm_name] = {
                    "query_key": cell["query_key"],
                    "query_mode": qmode,
                    "n_rows": len(cell["rows"]),
                    "present": out["present"],
                    "input_reached_k20": out["input_reached"],
                    "product_reached_k20": out["product_reached"],
                    "product_reached_k10_reported_only": sorted(k10_reach),
                    "input_minus_product_k20": out["input_minus_product"],
                    "product_minus_input_k20": out["product_minus_input"],
                }
                cell_records.append({
                    "query_key": cell["query_key"], "slug": slug,
                    "channel": cell["channel"], "language": lang,
                    "arm": arm_name, "query_mode": qmode,
                    "n_rows": len(cell["rows"]),
                    "present": out["present"],
                    "input_reached_k20": out["input_reached"],
                    "product_reached_k20": out["product_reached"],
                    "input_minus_product_k20": out["input_minus_product"],
                })

                if cell["query_key"] == ANCHOR_CELL or (
                        cell["channel"] == "merged"
                        and lang == ANCHOR_CELL.split(":")[2]
                        and slug == ANCHOR_CELL.split(":")[1]):
                    anchor_records.append({
                        "query_key": cell["query_key"],
                        "arm": arm_name,
                        "anchor_id": ANCHOR_ID,
                        "present": bool(out["present"]),
                        "input_rank": _rank(counter_ids, cell["rows"],
                                            input_order(cell), ANCHOR_ID),
                        "product_rank": _rank(
                            counter_ids, cell["rows"],
                            out["product_order"], ANCHOR_ID),
                    })
            per_lang[lang] = lang_out

        unions = {a: union_of(sets) for a, sets in arm_in_sets.items()}
        input_unions = {a: union_of(sets) for a, sets in arm_input_sets.items()}
        k10_unions = {a: union_of(sets) for a, sets in arm_k10_sets.items()}
        departed = sorted(unions["C_counter_product"]
                          - unions["M_merged_product_user_query"])
        added = sorted(unions["M_merged_product_user_query"]
                       - unions["B_baseline_product"])
        diag_pool_loss = sorted(
            unions["C_counter_product"]
            - unions["Mx_merged_counter_query_reported_only"])
        diag_query_loss = sorted(
            unions["Mx_merged_counter_query_reported_only"]
            - unions["M_merged_product_user_query"])

        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "reach_union": {a: sorted(v) for a, v in unions.items()},
            "input_reach_union_reported_only": {
                a: sorted(v) for a, v in input_unions.items()},
            "k10_reach_union_reported_only": {
                a: sorted(v) for a, v in k10_unions.items()},
            "departed_from_counter_only": departed,
            "added_over_baseline": added,
            "diagnostic_pool_merge_loss_reported_only": diag_pool_loss,
            "diagnostic_user_query_loss_reported_only": diag_query_loss,
            "counts": {
                "B_baseline_product": len(unions["B_baseline_product"]),
                "C_counter_product": len(unions["C_counter_product"]),
                "M_merged_product_user_query":
                    len(unions["M_merged_product_user_query"]),
                "Mx_merged_counter_query_reported_only":
                    len(unions["Mx_merged_counter_query_reported_only"]),
                "departed_from_counter_only": len(departed),
                "added_over_baseline": len(added),
            },
            "H1_merge_preserves_counter_reach": not departed,
            "H2_merged_adds_net_over_baseline": bool(added),
            "per_language": per_lang,
        })

    record["cells"] = cell_records
    record["questions"] = question_records

    # ---- controls ------------------------------------------------------ #
    record["controls"].append(c1)
    record["controls"].append(c2)

    known_total = sum(len(q.get("known_counter_ids") or [])
                      for q in questions.values())
    c3 = _gate("C3_non_vacuity_merged_pool", any_present_merged,
               "" if any_present_merged else
               "zero frozen known-counter ids are present in any merged pool",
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
    # present id (union) for every arm.
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        cids = [str(c["id"]) for c in questions[slug].get("known_counter_ids") or []]
        for arm, channel in (("B", "baseline"), ("C", "counter"), ("M", "merged")):
            keyset = []
            for lang in frozen.LANGUAGES:
                if channel == "merged":
                    keyset.append(f"merged:{slug}:{lang}")
                else:
                    keyset.append(f"{channel}:{slug}:{lang}")
            present_union, oracle_union = set(), set()
            empty_ok = True
            for key in keyset:
                cell = merged_by_key[key] if channel == "merged" else by_key[key]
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
                c9_bad.append(f"{arm}:{slug}")
    record["controls"].append(_gate(
        "C9_metric_liveness", not c9_bad,
        "" if not c9_bad else f"empty/oracle liveness failed for {c9_bad}",
        offenders=c9_bad))

    # C10 anchor presence (environment consistency only; ranks reported)
    anchor_counter = [a for a in anchor_records
                      if a["query_key"] == ANCHOR_CELL
                      and a["arm"] == "C_counter_product"]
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

    record["controls"].append(_gate(
        "C11_merged_construction_validity", not c11_bad,
        "" if not c11_bad else
        f"merged construction invalid for {c11_bad}",
        offenders=c11_bad,
        rule="baseline rows in order + counter-only rows (exact decision_id) "
             "in order; raw_docs 1:1; ids unique and non-empty"))

    # ---- reported-only duplicates -------------------------------------- #
    dup_gates = [gates.unique_ids(q, accepted_record)
                 for q in questions.values()]
    dup_ok = all(g["passed"] for g in dup_gates)
    record["controls"].append(_gate(
        "C8_duplicates_reported_only", dup_ok,
        "REPORTED_ONLY: duplicate alnum-core ids are a known property of this "
        "frozen cache and affect every arm; they cannot favour an arm in a "
        "relative reach claim",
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
    h1_falsified = any(q["departed_from_counter_only"] for q in question_records)
    no_net = all(not q["added_over_baseline"] for q in question_records)
    vacuous = not any_present_merged

    record["claim"] = {
        "rule": "verdict precedence: vacuous -> H1-merge-buries -> "
                "H2-no-net-value -> merged-preserves-and-adds",
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "any_known_counter_present_in_merged_pools": any_present_merged,
        "H1_falsified_any_question": h1_falsified,
        "H2_falsified_no_question_adds_net": no_net,
        "departed_from_counter_only_by_question":
            {q["slug"]: q["departed_from_counter_only"]
             for q in question_records},
        "added_over_baseline_by_question":
            {q["slug"]: q["added_over_baseline"] for q in question_records},
        "diagnostic_pool_merge_loss_by_question_reported_only":
            {q["slug"]: q["diagnostic_pool_merge_loss_reported_only"]
             for q in question_records},
        "diagnostic_user_query_loss_by_question_reported_only":
            {q["slug"]: q["diagnostic_user_query_loss_reported_only"]
             for q in question_records},
        "reach_counts": {
            q["slug"]: q["counts"] for q in question_records},
    }

    blocking_controls = (
        c1["passed"] and c2["passed"] and c3["passed"] and c4["passed"]
        and c5_ok and c6_ok and not c9_bad and pins_ok and anchor_present
        and not c11_bad)
    if not blocking_controls:
        failed = [c["gate"] for c in record["controls"]
                  if c["gate"].startswith("C") and c["passed"] is False]
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    else:
        verdict, code = decide_verdict(
            vacuous=vacuous, h1_falsified=h1_falsified,
            no_net_advantage=no_net)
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
