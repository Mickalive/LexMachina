"""LexMachina Evaluation — FAST-MVP COUNTER-PRESERVING REMEDY benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_HYPOTHESIS_V1.json``
and this instrument are committed BEFORE the first claim-bearing execution; the
freeze record pins both digests. Nothing here edits the frozen retrieval spec,
the accepted test file, any bar, rubric or verdict contract.

Question (the remedy the prior cycle handed Product)
---------------------------------------------------
The prior FAST-MVP cycle (47292473016) falsified H1: one user-query rerank of the
merged baseline+counter pool loses frozen counter authority the dedicated counter
channel reached alone. It handed Product two composition options: late fusion of
the two independently reranked channel heads, or a counter-preserving merge that
retains the counter head after the user-query rerank.

This benchmark measures, on the SAME frozen 4-question x 2-channel x 3-language
cached OpenCaseLaw population, at the SAME fixed list budget k=20 and with the
SHIPPED reranker, whether a frozen counter-preserving composition

  H_recover: reaches every frozen known counter authority the dedicated counter
             channel (C) reached alone, on every question; and
  H_noharm : also reaches every frozen known counter AND known relevant authority
             the baseline channel (B) reached, on every question.

The remedy is a deterministic priority merge with a counter quota q in
{5,10,15,20}: base head (k-q) then counter head (q), then fill from the tails.
Family CPM uses M (current merged user-query composition) as the base; family LF
uses B (baseline user-query rerank). q=20 degenerates to the counter head alone.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  COUNTER_PRESERVING_REMEDY_RECOVERS_AT_BUDGET (exit 0)
  LATE_FUSION_REMEDY_RECOVERS_AT_BUDGET (exit 0)
  REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE (exit 1)
  COMPOSITION_REMEDY_INSUFFICIENT_AT_BUDGET (exit 1)

Reuse: replay/metric/shipped-reranker/merged-pool helpers are imported from the
accepted FAST-MVP modules; the frozen spec, cache, accepted multilingual and
provenance suite are not modified. No universal-174k benchmark is run.

Exit codes: 0 remedy recovers at budget | 1 remedy falsified |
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
from evaluation.fast_mvp_merged_bundle_composition_benchmark import (  # noqa: E402
    merged_cell,
    reach_and_present,
    union_of,
)

SCHEMA = "lex-evaluation-fast-mvp-counter-preserving-remedy-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "2a96593cf91ce53dd8b9bd6f5277bed303fd5dcd79ccd190d2439bcb6c180f39")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_FREEZE_V1_2.json")
FREEZE_V1_1_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_FREEZE_V1_1.json")
FREEZE_V1_RELPATH = (
    "evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
PRIOR_RESULT_RELPATH = (
    "results/evaluation/fast_mvp_merged_bundle_composition_benchmark/47292473016.json")
PRIOR_RESULT_SHA256 = (
    "fc6677023084d12c46fccfe81f08cd98e57917ac9c5dde24bb01c3dc781dc093")
ANCHOR_CELL = "counter:petty-theft-dismissal:fr"
ANCHOR_ID = "ge_gerichte_CAPH_107_2004"

K_PRIMARY = 20
K_SECONDARY = 10
REMEDY_FAMILIES = ("CPM", "LF")
REMEDY_QUOTAS = (5, 10, 15, 20)

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

# Gates that report a known frozen-cache property but can never block or set the
# verdict.  They are also excluded from the diagnostic failed-controls list.
REPORTED_ONLY_GATES = frozenset({"C8_duplicates_reported_only"})

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20. It measures whether a FROZEN OFFLINE PROXY of two named "
    "composition remedies (counter-preserving merge / late fusion with a counter "
    "quota) recovers frozen known counter authority while preserving frozen "
    "baseline counter and relevant authority, at the SAME list budget as the "
    "current composition. It does NOT measure the live product's multi-channel "
    "union, the actual late-fusion implementation, absolute retrieval quality, "
    "absolute recall, answer correctness, label soundness, jurist utility, "
    "cluster/visual utility, serving readiness, or any live network property "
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

def remedy_ids(base_ids: list[str], counter_ids: list[str], quota: int,
               k: int = K_PRIMARY) -> list[str]:
    """Frozen counter-preserving priority merge.

    Priority = base[:k-q] then counter[:q] then base[k-q:] then counter[q:];
    return the first k unique non-empty decision_ids. q=k is the counter head
    alone; q=0 would be the base head alone.
    """
    quota = max(0, min(int(quota), int(k)))
    head = list(base_ids[:k - quota])
    ctr = list(counter_ids[:quota])
    tail = list(base_ids[k - quota:]) + list(counter_ids[quota:])
    out: list[str] = []
    seen: set[str] = set()
    for did in head + ctr + tail:
        did = str(did or "")
        if did and did not in seen:
            out.append(did)
            seen.add(did)
        if len(out) >= k:
            break
    return out


def reached_from_ids(gt_ids: list[str], ids: list[str], k: int = K_PRIMARY) -> set[str]:
    """Union reach of frozen GT ids in the first k ids of an ordered id list."""
    core_to_gt: dict[str, str] = {}
    for g in gt_ids:
        core_to_gt.setdefault(frozen.alnum_core(g), str(g))
    reached: set[str] = set()
    for did in ids[:k]:
        gt = core_to_gt.get(frozen.alnum_core(str(did or "")))
        if gt is not None:
            reached.add(gt)
    return reached


def ids_to_pool_order(ids: list[str], rows: list[dict]) -> list[int]:
    """Map an ordered id list to the first pool row index for each exact id.

    Used so every arm is scored through the SAME accepted ``reach_and_present``
    helper (row-core presence index) as the committed 47292473016 record.
    """
    first: dict[str, int] = {}
    for i, row in enumerate(rows):
        did = str(row.get("decision_id") or "")
        if did and did not in first:
            first[did] = i
    out: list[int] = []
    seen: set[int] = set()
    for did in ids:
        idx = first.get(str(did or ""))
        if idx is not None and idx not in seen:
            out.append(idx)
            seen.add(idx)
    return out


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
    prior_path = repo / PRIOR_RESULT_RELPATH

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": (
            "python -m evaluation.fast_mvp_counter_preserving_remedy_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "remedy_families": list(REMEDY_FAMILIES),
        "remedy_quotas": list(REMEDY_QUOTAS),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "merged_pool_is_offline_proxy": True,
        "remedy_is_offline_proxy": True,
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
        "remedy_frontier": [],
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

    # prior committed result (M reproduction anchor)
    prior = None
    prior_sha = None
    try:
        prior_sha = sha256_file(prior_path)
        prior = json.loads(prior_path.read_text(encoding="utf-8"))
    except Exception:
        prior = None

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    remedy_frontier: list[dict] = []
    anchor_records: list[dict] = []
    c12_bad: list[str] = []
    exact_id_divergences: list[dict] = []

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        relevant_ids = [str(x) for x in (question.get("authority_ids") or [])]
        per_lang: dict[str, Any] = {}

        # per-arm union accumulators (over languages)
        acc = {
            "B_counter": [], "B_relevant": [],
            "C_counter": [], "C_relevant": [],
            "M_counter": [], "M_relevant": [],
        }
        remedy_acc: dict[tuple[str, int], dict[str, list[set[str]]]] = {}
        for fam in REMEDY_FAMILIES:
            for q in REMEDY_QUOTAS:
                remedy_acc[(fam, q)] = {"counter": [], "relevant": []}

        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]
            mcell, merge_meta = merged_cell(bcell, ccell, query=bcell["query"])

            b_order, b_ids, b_prov = rerank_order(rerank, bcell)
            c_order, c_ids, c_prov = rerank_order(rerank, ccell)
            m_order, m_ids, m_prov = rerank_order(rerank, mcell)
            # determinism: rerun each reranker once
            _, b_ids2, _ = rerank_order(rerank, bcell)
            _, c_ids2, _ = rerank_order(rerank, ccell)
            _, m_ids2, _ = rerank_order(rerank, mcell)
            reranker_deterministic = (
                reranker_deterministic
                and b_ids == b_ids2 and c_ids == c_ids2 and m_ids == m_ids2)

            # Score every arm through the SAME accepted reach_and_present
            # helper as the committed 47292473016 record (row-core presence
            # index), so C11 reproduction is exact and the remedy comparison is
            # apples-to-apples.  The exact-id re-implementation is retained for
            # a REPORTED-ONLY divergence diagnostic only.
            b_counter, _ = reach_and_present(counter_ids, bcell["rows"],
                                             b_order, K_PRIMARY)
            b_relevant, _ = reach_and_present(relevant_ids, bcell["rows"],
                                              b_order, K_PRIMARY)
            c_counter, _ = reach_and_present(counter_ids, ccell["rows"],
                                             c_order, K_PRIMARY)
            c_relevant, _ = reach_and_present(relevant_ids, ccell["rows"],
                                              c_order, K_PRIMARY)
            m_counter, _ = reach_and_present(counter_ids, mcell["rows"],
                                             m_order, K_PRIMARY)
            m_relevant, _ = reach_and_present(relevant_ids, mcell["rows"],
                                              m_order, K_PRIMARY)
            acc["B_counter"].append(b_counter)
            acc["B_relevant"].append(b_relevant)
            acc["C_counter"].append(c_counter)
            acc["C_relevant"].append(c_relevant)
            acc["M_counter"].append(m_counter)
            acc["M_relevant"].append(m_relevant)
            any_present = any_present or bool(
                b_counter or b_relevant or c_counter or c_relevant
                or m_counter or m_relevant)

            # REPORTED-ONLY: the exact-id helper can differ from the accepted
            # row-core helper on an id-normalisation edge (e.g. a frozen GT id
            # whose row_cores omit the frozen alnum core).  The primary metric
            # stays the accepted helper; this records any divergence so the
            # claim can never silently depend on it.
            for label, ids, accepted in (
                    ("B", b_ids, b_counter), ("C", c_ids, c_counter),
                    ("M", m_ids, m_counter)):
                exact = reached_from_ids(counter_ids, ids, K_PRIMARY)
                if exact != accepted:
                    exact_id_divergences.append({
                        "slug": slug, "language": lang, "arm": label,
                        "exact_only": sorted(exact - accepted),
                        "accepted_only": sorted(accepted - exact),
                    })

            # present ids (for non-vacuity/report only) from the merged pool
            _mr, m_present = reach_and_present(
                counter_ids, mcell["rows"], list(range(len(mcell["rows"]))),
                len(mcell["rows"]) + 1)
            any_present = any_present or bool(m_present)

            lang_remedies: dict[str, Any] = {}
            merged_ids = [str(r.get("decision_id") or "") for r in mcell["rows"]]
            merged_id_set = set(merged_ids)
            for fam in REMEDY_FAMILIES:
                base_ids = m_ids if fam == "CPM" else b_ids
                for q in REMEDY_QUOTAS:
                    r_ids = remedy_ids(base_ids, c_ids, q, K_PRIMARY)
                    # C12 construction validity (per cell)
                    if (len(r_ids) > K_PRIMARY
                            or len(set(r_ids)) != len(r_ids)
                            or any(not x for x in r_ids)
                            or any(x not in merged_id_set for x in r_ids)):
                        c12_bad.append(f"{fam}:{q}:{slug}:{lang}")
                    r_order = ids_to_pool_order(r_ids, mcell["rows"])
                    r_counter, _ = reach_and_present(
                        counter_ids, mcell["rows"], r_order, K_PRIMARY)
                    r_relevant, _ = reach_and_present(
                        relevant_ids, mcell["rows"], r_order, K_PRIMARY)
                    remedy_acc[(fam, q)]["counter"].append(r_counter)
                    remedy_acc[(fam, q)]["relevant"].append(r_relevant)
                    lang_remedies[f"{fam}_q{q}"] = {
                        "n_ids": len(r_ids),
                        "counter_reached_k20": sorted(r_counter),
                        "relevant_reached_k20": sorted(r_relevant),
                    }

            # anchor (environment consistency only)
            if ckey == ANCHOR_CELL:
                for arm, cell, order, reranked_ids in (
                        ("B", bcell, b_order, b_ids),
                        ("C", ccell, c_order, c_ids),
                        ("M", mcell, m_order, m_ids)):
                    full = list(range(len(cell["rows"])))
                    present, _ = reach_and_present(
                        [ANCHOR_ID], cell["rows"], full, len(full) + 1)
                    anchor_records.append({
                        "arm": arm,
                        "cell": ANCHOR_CELL,
                        "id": ANCHOR_ID,
                        "present": bool(present),
                        "product_rank": _rank_in_ids(ANCHOR_ID, reranked_ids),
                    })

            per_lang[lang] = {
                "merged_meta": merge_meta,
                "B_counter_reached_k20": sorted(b_counter),
                "B_relevant_reached_k20": sorted(b_relevant),
                "C_counter_reached_k20": sorted(c_counter),
                "M_counter_reached_k20": sorted(m_counter),
                "M_relevant_reached_k20": sorted(m_relevant),
                "remedies": lang_remedies,
            }
            cell_records.append({
                "query_key": bkey, "slug": slug, "language": lang,
                "n_baseline": len(bcell["rows"]),
                "n_counter": len(ccell["rows"]),
                "n_merged": len(mcell["rows"]),
                "B_counter_reached_k20": sorted(b_counter),
                "B_relevant_reached_k20": sorted(b_relevant),
                "C_counter_reached_k20": sorted(c_counter),
                "M_counter_reached_k20": sorted(m_counter),
            })

        q_unions = {a: union_of(sets) for a, sets in acc.items()}
        q_remedies: dict[str, Any] = {}
        for (fam, q), sets in remedy_acc.items():
            q_remedies[f"{fam}_q{q}"] = {
                "counter_reach": sorted(union_of(sets["counter"])),
                "relevant_reach": sorted(union_of(sets["relevant"])),
            }
        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "n_authority_ids": len(relevant_ids),
            "authority_ids": relevant_ids,
            "reach_union": {a: sorted(v) for a, v in q_unions.items()},
            "remedies": q_remedies,
            "per_language": per_lang,
        })

    # ---- per-question remedy evaluation -------------------------------- #
    # Build lookup: slug -> unions
    qmap = {q["slug"]: q for q in question_records}
    for fam in REMEDY_FAMILIES:
        for q in REMEDY_QUOTAS:
            per_question: dict[str, Any] = {}
            all_recover = True
            all_noharm = True
            for slug in frozen.SLUG_ORDER:
                rec = qmap[slug]
                c_ctr = set(rec["reach_union"]["C_counter"])
                b_ctr = set(rec["reach_union"]["B_counter"])
                b_rel = set(rec["reach_union"]["B_relevant"])
                r = rec["remedies"][f"{fam}_q{q}"]
                r_ctr = set(r["counter_reach"])
                r_rel = set(r["relevant_reach"])
                recover = c_ctr <= r_ctr
                noharm_ctr = b_ctr <= r_ctr
                noharm_rel = b_rel <= r_rel
                noharm = noharm_ctr and noharm_rel
                all_recover = all_recover and recover
                all_noharm = all_noharm and noharm
                per_question[slug] = {
                    "recover_counter": recover,
                    "noharm_counter": noharm_ctr,
                    "noharm_relevant": noharm_rel,
                    "counter_missing_vs_C": sorted(c_ctr - r_ctr),
                    "counter_missing_vs_B": sorted(b_ctr - r_ctr),
                    "relevant_missing_vs_B": sorted(b_rel - r_rel),
                }
            remedy_frontier.append({
                "family": fam, "quota": q,
                "all_recover": all_recover,
                "all_noharm": all_noharm,
                "success": all_recover and all_noharm,
                "per_question": per_question,
            })

    record["cells"] = cell_records
    record["questions"] = question_records
    record["remedy_frontier"] = remedy_frontier
    record["exact_id_reach_divergence_reported_only"] = exact_id_divergences

    # ---- controls ------------------------------------------------------ #
    record["controls"].append(c1)
    record["controls"].append(c2)

    known_total = sum(len(q.get("known_counter_ids") or [])
                      for q in questions.values())
    relevant_total = sum(len(q.get("authority_ids") or [])
                         for q in questions.values())
    c3 = _gate("C3_non_vacuity", any_present,
               "" if any_present else
               "zero frozen counter or relevant ids are present in any pool",
               n_known_counter_ids=known_total,
               n_authority_ids=relevant_total)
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

    # C9 metric liveness (B, C, M)
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        cids = [str(c["id"]) for c in questions[slug].get("known_counter_ids") or []]
        for channel in ("baseline", "counter", "merged"):
            present_union, oracle_union = set(), set()
            empty_ok = True
            for lang in frozen.LANGUAGES:
                if channel == "merged":
                    bcell = by_key[f"baseline:{slug}:{lang}"]
                    ccell = by_key[f"counter:{slug}:{lang}"]
                    cell, _ = merged_cell(bcell, ccell, query=bcell["query"])
                else:
                    cell = by_key[f"{channel}:{slug}:{lang}"]
                rows = cell["rows"]
                empty_reach, _ = reach_and_present(cids, rows, [], K_PRIMARY)
                if empty_reach:
                    empty_ok = False
                cores = {frozen.alnum_core(g) for g in cids}
                present_idx = [i for i, r in enumerate(rows)
                               if cores & gates.row_cores(r)]
                present_set = set(present_idx)
                absent_idx = [i for i in range(len(rows)) if i not in present_set]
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

    # C10 anchor presence
    anchor_counter = [a for a in anchor_records if a["arm"] == "C"]
    anchor_present = bool(anchor_counter) and bool(anchor_counter[0]["present"])
    record["anchor"] = {
        "cell": ANCHOR_CELL, "id": ANCHOR_ID,
        "present": anchor_present, "records": anchor_records,
        "note": ("Presence anchors environment consistency; ranks are reported "
                 "and never gated."),
    }
    record["controls"].append(_gate(
        "C10_named_anchor_presence", anchor_present,
        "" if anchor_present else
        f"{ANCHOR_ID} is absent from the frozen anchor cell {ANCHOR_CELL}",
        cell=ANCHOR_CELL, id=ANCHOR_ID,
        product_rank=(anchor_counter[0]["product_rank"] if anchor_counter else None)))

    # C11 M reproduction vs committed 47292473016
    c11_bad: list[str] = []
    prior_match = {
        "prior_result_present": prior is not None,
        "prior_result_sha256": prior_sha,
        "prior_result_sha_matches_pin": prior_sha == PRIOR_RESULT_SHA256,
    }
    if prior is None or prior_sha != PRIOR_RESULT_SHA256:
        c11_bad.append("prior_result_missing_or_sha_drift")
    else:
        prior_q = {q["slug"]: q for q in prior.get("questions", [])}
        for slug in frozen.SLUG_ORDER:
            if slug not in prior_q:
                c11_bad.append(f"{slug}:missing_in_prior")
                continue
            cur = qmap[slug]["reach_union"]
            pru = prior_q[slug]["reach_union"]
            pairs = (
                ("B_counter", "B_baseline_product"),
                ("C_counter", "C_counter_product"),
                ("M_counter", "M_merged_product_user_query"),
            )
            for cur_key, prior_key in pairs:
                if set(cur[cur_key]) != set(pru.get(prior_key, [])):
                    c11_bad.append(f"{slug}:{cur_key}")
    record["controls"].append(_gate(
        "C11_M_reproduction", not c11_bad,
        "" if not c11_bad else
        f"current B/C/M reach differs from committed 47292473016 for {c11_bad}",
        prior=prior_match, offenders=c11_bad))

    # C12 remedy construction validity + q=20 CPM == C head
    cpm20 = next((r for r in remedy_frontier
                  if r["family"] == "CPM" and r["quota"] == 20), None)
    if cpm20 is not None:
        for slug in frozen.SLUG_ORDER:
            c_ctr = set(qmap[slug]["reach_union"]["C_counter"])
            r_ctr = set(qmap[slug]["remedies"]["CPM_q20"]["counter_reach"])
            if c_ctr != r_ctr:
                c12_bad.append(f"{slug}:CPM_q20_ne_C")
    record["controls"].append(_gate(
        "C12_remedy_construction_validity", not c12_bad,
        "" if not c12_bad else
        f"remedy construction invalid for {c12_bad}",
        offenders=c12_bad,
        rule="<=k unique non-empty ids from the merged pool; CPM q=20 reaches "
             "the same counter set as the C head"))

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
    cpm_success = [r for r in remedy_frontier
                   if r["family"] == "CPM" and r["success"]]
    lf_success = [r for r in remedy_frontier
                  if r["family"] == "LF" and r["success"]]
    any_recover_all = [r for r in remedy_frontier if r["all_recover"]]
    vacuous = not any_present

    blocking_controls = (
        c1["passed"] and c2["passed"] and c3["passed"] and c4["passed"]
        and c5_ok and c6_ok and not c9_bad and pins_ok and anchor_present
        and not c11_bad and not c12_bad)
    if not blocking_controls:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = [
            c["gate"] for c in record["controls"]
            if c["gate"].startswith("C") and c["passed"] is False
            and c["gate"] not in REPORTED_ONLY_GATES]
    elif vacuous:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = []
    elif cpm_success:
        best = min(cpm_success, key=lambda r: r["quota"])
        record["verdict"] = "COUNTER_PRESERVING_REMEDY_RECOVERS_AT_BUDGET"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
        record["smallest_successful_quota"] = {
            "family": "CPM", "quota": best["quota"]}
    elif lf_success:
        best = min(lf_success, key=lambda r: r["quota"])
        record["verdict"] = "LATE_FUSION_REMEDY_RECOVERS_AT_BUDGET"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
        record["smallest_successful_quota"] = {
            "family": "LF", "quota": best["quota"]}
    elif any_recover_all:
        record["verdict"] = "REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
        record["smallest_successful_quota"] = None
    else:
        record["verdict"] = "COMPOSITION_REMEDY_INSUFFICIENT_AT_BUDGET"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
        record["smallest_successful_quota"] = None

    record["claim"] = {
        "rule": "vacuous -> CPM success (smallest q) -> LF success (smallest q) "
                "-> recover-but-trades-baseline -> composition-insufficient",
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "authority_ids_total": relevant_total,
        "any_frozen_id_present": any_present,
        "frontier": [
            {"family": r["family"], "quota": r["quota"],
             "all_recover": r["all_recover"], "all_noharm": r["all_noharm"],
             "success": r["success"]}
            for r in remedy_frontier],
        "verdict": record.get("verdict"),
        "smallest_successful_quota": record.get("smallest_successful_quota"),
    }

    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(
        1 for c in record["controls"] if c["passed"] is True)
    record["no_174k_benchmark_rerun"] = True
    return record["exit_code"], record


def _rank_in_ids(target: str, ids: list[str]) -> int | None:
    core = frozen.alnum_core(target)
    for pos, did in enumerate(ids):
        if frozen.alnum_core(str(did or "")) == core:
            return pos
    return None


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
