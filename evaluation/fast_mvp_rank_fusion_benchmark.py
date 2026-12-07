"""LexMachina Evaluation — FAST-MVP RANK-FUSION benchmark (run 47728627507).

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_RANK_FUSION_47728627507_HYPOTHESIS_V1.json`` and this
instrument are committed BEFORE the first claim-bearing execution; the freeze
record pins both digests. Nothing here edits the frozen retrieval spec, the
accepted test file, any bar, rubric or verdict contract.

Question (the remedy the prior cycle left open)
-----------------------------------------------
Cycle 47323519861 measured the counter-quota splice frontier to its boundary: a
positional counter quota recovers every counter authority the dedicated counter
channel reached, but trades baseline authority. This benchmark measures a REAL
label-free late fusion of the two independently reranked channel heads:

  H_recover: at k=20, reciprocal rank fusion (RRF_K=60) of the baseline product
             order B and the counter product order C reaches, on every question,
             every frozen known counter authority C reached alone; and
  H_noharm : the same fused list also reaches every frozen known counter AND
             relevant authority B reached at k=20.

It is NOT a re-run of the quota splice the prior cycle called "late fusion"
(that arm was B[:k-q]+C[:q]); RRF is a standard rank-fusion rule using no
ground-truth labels. Two reach-protection splice diagnostics (one labelled upper
bound, one label-free) are reported only and never set the verdict.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  RRF_RECOVERS_COUNTER_AND_PRESERVES_BASELINE_AT_BUDGET (exit 0)
  RRF_RECOVERS_COUNTER_BUT_TRADES_BASELINE (exit 1)
  RRF_INSUFFICIENT_AT_BUDGET (exit 1)

Reuse: replay/metric/shipped-reranker/merged-pool helpers are imported from the
accepted FAST-MVP modules; the frozen spec, cache, accepted multilingual and
provenance suite are not modified. No universal-174k benchmark is run.

Exit codes: 0 RRF recovers at budget | 1 RRF falsified |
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
    rank_of,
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

SCHEMA = "lex-evaluation-fast-mvp-rank-fusion-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_RANK_FUSION_47728627507_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "663760a6fd8060fafb627fe91f3e85995972e88530792f0f46e6d069e9e0e08c")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_RANK_FUSION_47728627507_FREEZE_V1.json")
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
RRF_K_PRIMARY = 60
RRF_K_SENSITIVITY = (0, 10, 60)
SPLICE_QUOTAS = (5, 10, 15, 20)

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

REPORTED_ONLY_GATES = frozenset({"C8_duplicates_reported_only"})

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20. It measures whether a FROZEN OFFLINE PROXY of reciprocal "
    "rank fusion of the two independently reranked channel heads recovers frozen "
    "known counter authority while preserving frozen baseline counter and relevant "
    "authority, at the SAME list budget as the current composition. The splice "
    "frontiers are REPORTED-ONLY diagnostics (the oracle one uses frozen labels and "
    "is an upper bound, never a product claim). It does NOT measure the live "
    "product's multi-channel union, the actual live RRF implementation, absolute "
    "retrieval quality/recall, answer correctness, label soundness, jurist utility, "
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

def rrf_ids(b_ids: list[str], c_ids: list[str], k: int = K_PRIMARY,
            rrf_k: int = RRF_K_PRIMARY) -> list[str]:
    """Reciprocal rank fusion of two ordered id lists.

    score(d) = sum over channels that list d of 1/(rrf_k + rank), rank 1-based.
    Unique non-empty ids sorted by (-score, best_rank, decision_id), first k.
    Deterministic and invariant to argument order.
    """
    scores: dict[str, float] = {}
    best_rank: dict[str, int] = {}
    for ids in (b_ids, c_ids):
        seen: set[str] = set()
        for pos, did in enumerate(ids):
            did = str(did or "")
            if not did or did in seen:
                continue
            seen.add(did)
            scores[did] = scores.get(did, 0.0) + 1.0 / (int(rrf_k) + pos + 1)
            best_rank[did] = min(best_rank.get(did, 1 << 30), pos)
    ordered = sorted(scores, key=lambda d: (-scores[d], best_rank[d], d))
    return ordered[:k]


def splice_ids(protected: list[str], base_ids: list[str],
               counter_ids: list[str], quota: int,
               k: int = K_PRIMARY) -> list[str]:
    """Frozen reach-protected priority splice.

    priority = protected (in given order) then counter[:q] then base then
    counter[q:]; first k unique non-empty ids. q=k is the counter head alone.
    """
    quota = max(0, min(int(quota), int(k)))
    out: list[str] = []
    seen: set[str] = set()
    priority = list(protected) + list(counter_ids[:quota]) + list(base_ids) \
        + list(counter_ids[quota:])
    for did in priority:
        did = str(did or "")
        if did and did not in seen:
            out.append(did)
            seen.add(did)
        if len(out) >= k:
            break
    return out


def reached_from_ids(gt_ids: list[str], ids: list[str],
                     k: int = K_PRIMARY) -> set[str]:
    """Union reach of frozen GT ids in the first k ids (exact-id helper).

    Reported only; the primary metric uses the accepted row-core helper.
    """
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
    """Map an ordered id list to the first pool row index for each exact id."""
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


def evaluate_arm(*, counter_union: set[str], relevant_union: set[str],
                 c_counter: set[str], b_counter: set[str],
                 b_relevant: set[str]) -> dict:
    """Recover/noharm verdict for one arm at the question level."""
    recover = c_counter <= counter_union
    noharm_ctr = b_counter <= counter_union
    noharm_rel = b_relevant <= relevant_union
    return {
        "recover_counter": recover,
        "noharm_counter": noharm_ctr,
        "noharm_relevant": noharm_rel,
        "noharm": noharm_ctr and noharm_rel,
        "success": recover and noharm_ctr and noharm_rel,
        "counter_missing_vs_C": sorted(c_counter - counter_union),
        "counter_missing_vs_B": sorted(b_counter - counter_union),
        "relevant_missing_vs_B": sorted(b_relevant - relevant_union),
    }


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
        "entry_point": "python -m evaluation.fast_mvp_rank_fusion_benchmark",
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "rrf_k_primary": RRF_K_PRIMARY,
        "rrf_k_sensitivity_reported_only": list(RRF_K_SENSITIVITY),
        "splice_quotas_reported_only": list(SPLICE_QUOTAS),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "merged_pool_is_offline_proxy": True,
        "rrf_is_offline_proxy": True,
        "splice_diagnostics_reported_only": True,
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
        "rrf_primary": {}, "rrf_sensitivity_reported_only": [],
        "oracle_splice_frontier_reported_only": [],
        "overlap_splice_frontier_reported_only": [],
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

    # prior committed result (B/C/M reproduction anchor)
    prior = None
    prior_sha = None
    try:
        prior_sha = sha256_file(prior_path)
        prior = json.loads(prior_path.read_text(encoding="utf-8"))
    except Exception:
        prior = None

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    rrf_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []
    c12_bad: list[str] = []
    exact_id_divergences: list[dict] = []

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        relevant_ids = [str(x) for x in (question.get("authority_ids") or [])]

        acc: dict[str, dict[str, list[set[str]]]] = {}

        def _acc(name: str) -> dict[str, list[set[str]]]:
            return acc.setdefault(name, {"counter": [], "relevant": []})

        per_lang: dict[str, Any] = {}
        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]
            mcell, merge_meta = merged_cell(bcell, ccell, query=bcell["query"])

            b_order, b_ids, b_prov = rerank_order(rerank, bcell)
            c_order, c_ids, c_prov = rerank_order(rerank, ccell)
            m_order, m_ids, m_prov = rerank_order(rerank, mcell)
            _, b_ids2, _ = rerank_order(rerank, bcell)
            _, c_ids2, _ = rerank_order(rerank, ccell)
            _, m_ids2, _ = rerank_order(rerank, mcell)
            reranker_deterministic = (
                reranker_deterministic
                and b_ids == b_ids2 and c_ids == c_ids2 and m_ids == m_ids2)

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
            for name, ctr, rel in (("B", b_counter, b_relevant),
                                   ("C", c_counter, c_relevant),
                                   ("M", m_counter, m_relevant)):
                _acc(name)["counter"].append(ctr)
                _acc(name)["relevant"].append(rel)
            any_present = any_present or bool(
                b_counter or b_relevant or c_counter or c_relevant
                or m_counter or m_relevant)

            # REPORTED-ONLY exact-id divergence diagnostic.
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

            _mr, m_present = reach_and_present(
                counter_ids, mcell["rows"], list(range(len(mcell["rows"]))),
                len(mcell["rows"]) + 1)
            any_present = any_present or bool(m_present)

            merged_ids = [str(r.get("decision_id") or "") for r in mcell["rows"]]
            merged_id_set = set(merged_ids)

            def _score_ids(ids: list[str], tag: str) -> tuple[set[str], set[str]]:
                if (len(ids) > K_PRIMARY or len(set(ids)) != len(ids)
                        or any(not x for x in ids)
                        or any(x not in merged_id_set for x in ids)):
                    c12_bad.append(f"{tag}:{slug}:{lang}")
                order = ids_to_pool_order(ids, mcell["rows"])
                ctr, _ = reach_and_present(counter_ids, mcell["rows"], order,
                                           K_PRIMARY)
                rel, _ = reach_and_present(relevant_ids, mcell["rows"], order,
                                           K_PRIMARY)
                return ctr, rel

            lang_arms: dict[str, Any] = {}

            # ---- primary RRF + sensitivity ----
            for rrf_k in RRF_K_SENSITIVITY:
                r_ids = rrf_ids(b_ids, c_ids, K_PRIMARY, rrf_k)
                if rrf_ids(b_ids, c_ids, K_PRIMARY, rrf_k) != \
                        rrf_ids(c_ids, b_ids, K_PRIMARY, rrf_k):
                    c12_bad.append(f"RRF_order_variance:k{rrf_k}:{slug}:{lang}")
                r_ctr, r_rel = _score_ids(r_ids, f"RRF_k{rrf_k}")
                name = "RRF" if rrf_k == RRF_K_PRIMARY else f"RRF_k{rrf_k}"
                _acc(name)["counter"].append(r_ctr)
                _acc(name)["relevant"].append(r_rel)
                lang_arms[name] = {
                    "n_ids": len(r_ids),
                    "counter_reached_k20": sorted(r_ctr),
                    "relevant_reached_k20": sorted(r_rel),
                }

            # ---- reported-only splice diagnostics ----
            # oracle protection: B[:k] ids whose core is a GT id B reached.
            protected_core = {frozen.alnum_core(g) for g in (b_counter | b_relevant)}
            oracle_protected: list[str] = []
            seen_p: set[str] = set()
            for did in b_ids[:K_PRIMARY]:
                core = frozen.alnum_core(did)
                if core in protected_core and did not in seen_p:
                    oracle_protected.append(did)
                    seen_p.add(did)
            # label-free overlap protection: B[:k] ids present in counter pool.
            c_pool_cores = set(presence_index(ccell["rows"]).keys())
            overlap_protected: list[str] = []
            seen_o: set[str] = set()
            for did in b_ids[:K_PRIMARY]:
                if frozen.alnum_core(did) in c_pool_cores and did not in seen_o:
                    overlap_protected.append(did)
                    seen_o.add(did)

            for q in SPLICE_QUOTAS:
                for fam, protected in (("RPS_ORACLE", oracle_protected),
                                       ("RPS_OVERLAP", overlap_protected)):
                    s_ids = splice_ids(protected, m_ids, c_ids, q, K_PRIMARY)
                    s_ctr, s_rel = _score_ids(s_ids, f"{fam}_q{q}")
                    _acc(f"{fam}_q{q}")["counter"].append(s_ctr)
                    _acc(f"{fam}_q{q}")["relevant"].append(s_rel)
                    lang_arms[f"{fam}_q{q}"] = {
                        "n_ids": len(s_ids),
                        "n_protected": len(protected),
                        "counter_reached_k20": sorted(s_ctr),
                        "relevant_reached_k20": sorted(s_rel),
                    }

            # anchor
            if ckey == ANCHOR_CELL:
                for arm, cell, order, reranked_ids in (
                        ("B", bcell, b_order, b_ids),
                        ("C", ccell, c_order, c_ids),
                        ("M", mcell, m_order, m_ids)):
                    full = list(range(len(cell["rows"])))
                    present, _ = reach_and_present(
                        [ANCHOR_ID], cell["rows"], full, len(full) + 1)
                    anchor_records.append({
                        "arm": arm, "cell": ANCHOR_CELL, "id": ANCHOR_ID,
                        "present": bool(present),
                        "product_rank": rank_of(ANCHOR_ID,
                                                presence_index(cell["rows"]),
                                                order),
                    })

            per_lang[lang] = {
                "merged_meta": merge_meta,
                "B_counter_reached_k20": sorted(b_counter),
                "B_relevant_reached_k20": sorted(b_relevant),
                "C_counter_reached_k20": sorted(c_counter),
                "M_counter_reached_k20": sorted(m_counter),
                "M_relevant_reached_k20": sorted(m_relevant),
                "arms": lang_arms,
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

        q_union = {name: {ch: sorted(union_of(sets)) for ch, sets in d.items()}
                   for name, d in acc.items()}
        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "n_authority_ids": len(relevant_ids),
            "authority_ids": relevant_ids,
            "reach_union": q_union,
            "per_language": per_lang,
        })

    record["cells"] = cell_records
    record["questions"] = question_records
    record["exact_id_reach_divergence_reported_only"] = exact_id_divergences

    # ---- per-question arm evaluation ----------------------------------- #
    qmap = {q["slug"]: q for q in question_records}

    def _arm_eval(arm: str) -> dict:
        per_question: dict[str, Any] = {}
        all_recover = True
        all_noharm = True
        for slug in frozen.SLUG_ORDER:
            rec = qmap[slug]
            c_ctr = set(rec["reach_union"]["C"]["counter"])
            b_ctr = set(rec["reach_union"]["B"]["counter"])
            b_rel = set(rec["reach_union"]["B"]["relevant"])
            if arm not in rec["reach_union"]:
                per_question[slug] = {"missing_arm": True}
                all_recover = False
                all_noharm = False
                continue
            r_ctr = set(rec["reach_union"][arm]["counter"])
            r_rel = set(rec["reach_union"][arm]["relevant"])
            ev = evaluate_arm(counter_union=r_ctr, relevant_union=r_rel,
                              c_counter=c_ctr, b_counter=b_ctr,
                              b_relevant=b_rel)
            per_question[slug] = ev
            all_recover = all_recover and ev["recover_counter"]
            all_noharm = all_noharm and ev["noharm"]
        return {
            "arm": arm,
            "all_recover": all_recover,
            "all_noharm": all_noharm,
            "success": all_recover and all_noharm,
            "per_question": per_question,
        }

    rrf_primary = _arm_eval("RRF")
    record["rrf_primary"] = rrf_primary
    for rrf_k in RRF_K_SENSITIVITY:
        name = "RRF" if rrf_k == RRF_K_PRIMARY else f"RRF_k{rrf_k}"
        ev = _arm_eval(name)
        ev["rrf_k"] = rrf_k
        ev["reported_only"] = rrf_k != RRF_K_PRIMARY
        record["rrf_sensitivity_reported_only"].append(ev)
    for q in SPLICE_QUOTAS:
        ev = _arm_eval(f"RPS_ORACLE_q{q}")
        ev["quota"] = q
        ev["reported_only"] = True
        record["oracle_splice_frontier_reported_only"].append(ev)
    for q in SPLICE_QUOTAS:
        ev = _arm_eval(f"RPS_OVERLAP_q{q}")
        ev["quota"] = q
        ev["reported_only"] = True
        record["overlap_splice_frontier_reported_only"].append(ev)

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

    # C9 metric liveness (B, C, M, RRF)
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        cids = [str(c["id"])
                for c in questions[slug].get("known_counter_ids") or []]
        for channel in ("baseline", "counter", "merged", "rrf"):
            present_union, oracle_union = set(), set()
            empty_ok = True
            for lang in frozen.LANGUAGES:
                if channel in ("merged", "rrf"):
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
        product_rank=(anchor_counter[0]["product_rank"]
                      if anchor_counter else None)))

    # C11 B/C/M reproduction vs committed 47292473016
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
                ("B", "counter", "B_baseline_product"),
                ("C", "counter", "C_counter_product"),
                ("M", "counter", "M_merged_product_user_query"),
            )
            for arm, ch, prior_key in pairs:
                if set(cur[arm][ch]) != set(pru.get(prior_key, [])):
                    c11_bad.append(f"{slug}:{arm}:{ch}")
    record["controls"].append(_gate(
        "C11_M_reproduction", not c11_bad,
        "" if not c11_bad else
        f"current B/C/M reach differs from committed 47292473016 for {c11_bad}",
        prior=prior_match, offenders=c11_bad))

    # C12 fusion/splice construction validity (+ RRF q/family endpoints)
    c12 = _gate("C12_fusion_construction_validity", not c12_bad,
                "" if not c12_bad else
                f"fusion/splice construction invalid for {c12_bad}",
                offenders=c12_bad,
                rule="<=k unique non-empty ids from the merged pool; RRF is "
                     "argument-order invariant")
    record["controls"].append(c12)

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
    elif rrf_primary["success"]:
        record["verdict"] = "RRF_RECOVERS_COUNTER_AND_PRESERVES_BASELINE_AT_BUDGET"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
    elif rrf_primary["all_recover"] and not rrf_primary["all_noharm"]:
        record["verdict"] = "RRF_RECOVERS_COUNTER_BUT_TRADES_BASELINE"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
    else:
        record["verdict"] = "RRF_INSUFFICIENT_AT_BUDGET"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []

    # diagnostic headroom summaries (never set the verdict)
    oracle_success = [r for r in record["oracle_splice_frontier_reported_only"]
                      if r["success"]]
    overlap_success = [r for r in record["overlap_splice_frontier_reported_only"]
                       if r["success"]]
    record["oracle_headroom_reported_only"] = {
        "success_exists": bool(oracle_success),
        "smallest_successful_quota": (min(r["quota"] for r in oracle_success)
                                      if oracle_success else None),
        "note": "LABELLED upper bound; uses frozen GT to choose protected ids; "
                "never a product claim.",
    }
    record["overlap_headroom_reported_only"] = {
        "success_exists": bool(overlap_success),
        "smallest_successful_quota": (min(r["quota"] for r in overlap_success)
                                      if overlap_success else None),
        "note": "Label-free channel-overlap protection; reported only.",
    }
    record["rrf_primary_failed_controls_reported_only"] = record.get(
        "failed_controls", [])

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, indent=2, sort_keys=True,
                                  ensure_ascii=False) + "\n", encoding="utf-8")
        record["output_path"] = str(out)
    return record["exit_code"], record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--product-root", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out) if args.out else None
    code, _rec = run(args.run_id, out, args.product_root, REPO_ROOT)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
