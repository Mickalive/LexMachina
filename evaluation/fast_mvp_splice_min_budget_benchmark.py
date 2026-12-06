#!/usr/bin/env python3
"""LexMachina Evaluation — FAST-MVP MINIMUM-RANK-DEPTH (budget) benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_SPLICE_MIN_BUDGET_47628901891_HYPOTHESIS_V1.json`` and
this instrument are committed BEFORE the first claim-bearing execution; the
freeze record pins both digests and this instrument re-verifies them (and its
own digest) at run start. Nothing here edits the frozen retrieval spec, the
accepted test file, any bar, rubric or verdict contract.

Question (the number every prior FAST-MVP composition cycle left unpublished)
--------------------------------------------------------------------------
47323519861 (quota family) and 47624947201 (splice family) both scored their
constructions at ONE fixed budget, k=20, and both returned "recovers but trades
baseline". 47292473016 scored the shipped merged composition at the same single
budget and found it misses two counter authorities. What none of them published
is the number the product needs in order to choose between *raise the list
depth* and *change the ordering*: **the minimum rank depth at which an ordering
first satisfies BOTH frozen requirements**.

This instrument computes exactly that, for five arms:

  M      the shipped merged composition (the arm the product actually serves)
  MIN_M  best-rank splice of M with the counter head C      (frozen 47624947201)
  ALT_M  round-robin interleave of M with the counter head C (frozen 47624947201)
  MIN_B  best-rank splice of the baseline head B with C      (frozen 47624947201)
  ALT_B  round-robin interleave of B with C                  (frozen 47624947201)

Every arm's ordering is built by the SAME shipped reranker and the SAME frozen
label-free constructions, then evaluated through the SAME accepted
``rank_of`` / ``presence_index`` / ``reach_and_present`` helpers the frozen
recover/noharm predicates use - so ``satisfies_at(20)`` is by construction the
same conjunction the committed frontiers evaluate at k=20. That equality is
control C11 and is BLOCKING: if it does not hold, the run is
NOT_MEASURED_BOUNDARY_DISAGREES (exit 2), never a pass.

No budget bar is set. The only swept quantity is the existing list depth,
reported as an exact per-arm minimum with the binding id named.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS                      (exit 2)
  NOT_MEASURED_ENVIRONMENT_ERROR            (exit 2)
  NOT_MEASURED_BOUNDARY_DISAGREES           (exit 2)
  MIN_BUDGET_EXCEEDS_K20_ALL_ARMS           (exit 1)
  SOME_ARM_MEETS_BOTH_AT_K20                (exit 0)

Exit codes: 0 some arm meets both at the reference budget | 1 no arm does |
            2 not measured / boundary disagreement (never a pass).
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
    rerank_order,
)
from evaluation.fast_mvp_merged_bundle_composition_benchmark import (  # noqa: E402
    merged_cell,
    reach_and_present,
)
from evaluation.fast_mvp_reach_protected_splice_benchmark import (  # noqa: E402
    INF_RANK,
    SPLICE_FAMILIES,
    SPLICE_LABELS,
    ids_to_pool_order,
    splice_ids,
)

SCHEMA = "lex-evaluation-fast-mvp-splice-min-budget-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_SPLICE_MIN_BUDGET_47628901891_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_SPLICE_MIN_BUDGET_47628901891_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"

#: Committed frontiers this run reproduces at k=20 (C11). Never re-scored.
PRIOR_SPLICE_RELPATH = (
    "results/evaluation/fast_mvp_reach_protected_splice_benchmark/"
    "47624947201.json")
PRIOR_COMPOSITION_RELPATH = (
    "results/evaluation/fast_mvp_merged_bundle_composition_benchmark/"
    "47292473016.json")
PRIOR_COMPOSITION_SHA256 = (
    "fc6677023084d12c46fccfe81f08cd98e57917ac9c5dde24bb01c3dc781dc093")

ANCHOR_CELL = "counter:petty-theft-dismissal:fr"
ANCHOR_ID = "ge_gerichte_CAPH_107_2004"

K_REFERENCE = 20
ARM_LABELS: tuple[str, ...] = ("M",) + tuple(SPLICE_LABELS)

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

REPORTED_ONLY_GATES = frozenset({"C8_duplicates_reported_only"})

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population. It reports, for the shipped merged composition and four "
    "already-frozen label-free splice proxies, the exact minimum rank depth at "
    "which each ordering first both recovers the counter channel's frozen known "
    "contrary/limiting authority and preserves the baseline's frozen known "
    "counter and relevant authority. It does NOT measure the live product's "
    "served list depth, any product configuration, absolute retrieval quality, "
    "absolute recall, answer correctness, label soundness, jurist utility, "
    "cluster/visual utility, serving readiness, or any live network property "
    "(network_calls=0). It proposes no budget, sets no bar and issues no serve "
    "verdict; whether any reported depth is servable is a Product/control-plane "
    "decision this instrument deliberately does not make. It edits no frozen "
    "bar, rubric, threshold, predicate or verdict contract."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pure helpers (unit-testable without the product or the cache)
# --------------------------------------------------------------------------- #

def depth_of(gt_ids: list[str], index: dict[str, list[int]],
             order: list[int]) -> dict[str, int | None]:
    """1-based first position of every gt id under one row ordering.

    ``None`` means the id is not carried by this ordering's pool at all. The
    helper is the accepted ``rank_of`` so the number is identical to the one
    the frozen reach predicates use.
    """
    out: dict[str, int | None] = {}
    for gid in gt_ids:
        r = rank_of(str(gid), index, order)
        out[str(gid)] = None if r is None else r + 1
    return out


def question_depth(required: set[str],
                   per_lang_depth: dict[str, dict[str, int | None]]
                   ) -> dict[str, Any]:
    """Union-level depth of each required id: MIN over languages.

    The frozen recover/noharm predicates are evaluated on per-question unions
    over fr/de/it, so an id counts as reached as soon as ONE language list
    carries it within budget. The depth of one id is therefore the smallest
    depth it has in any language.
    """
    detail: dict[str, Any] = {}
    binding: str | None = None
    binding_depth = -1
    unreachable: list[str] = []
    for gid in sorted(required):
        langs = {lang: d.get(gid) for lang, d in per_lang_depth.items()}
        finite = [v for v in langs.values() if v is not None]
        if not finite:
            detail[gid] = {"depth": None, "per_language": langs}
            unreachable.append(gid)
            continue
        d = min(finite)
        detail[gid] = {"depth": d, "per_language": langs}
        if d > binding_depth:
            binding_depth, binding = d, gid
    if unreachable:
        return {"k_star": None, "reason": "unreachable",
                "unreachable_ids": sorted(unreachable),
                "binding_id": None, "binding_depth": None,
                "per_id": detail}
    return {"k_star": binding_depth, "reason": None,
            "unreachable_ids": [], "binding_id": binding,
            "binding_depth": binding_depth, "per_id": detail}


def k_star_of(per_question: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Arm-level k* = max over questions; null when any question is unreachable."""
    if any(v.get("k_star") is None for v in per_question.values()):
        bad = sorted(q for q, v in per_question.items()
                     if v.get("k_star") is None)
        return {"k_star": None, "reason": "unreachable",
                "unreachable_questions": bad,
                "binding_question": None, "binding_id": None}
    q = max(per_question.items(), key=lambda kv: kv[1]["k_star"])
    return {"k_star": q[1]["k_star"], "reason": None,
            "unreachable_questions": [],
            "binding_question": q[0],
            "binding_id": q[1].get("binding_id")}


def satisfies_at(required: set[str],
                 per_lang_depth: dict[str, dict[str, int | None]],
                 k: int) -> bool:
    """True iff every required id is carried within depth k by some language."""
    for gid in required:
        vals = [d.get(gid) for d in per_lang_depth.values()]
        if not any(v is not None and v <= k for v in vals):
            return False
    return True


def _gate(name: str, passed: bool | None, detail: str, **measured: Any) -> dict:
    return {"gate": name, "passed": passed, "detail": detail,
            **measured}


def _manifest_sha256(cache_dir: Path) -> tuple[str, int]:
    """Byte-identical to the helper that produced the freeze pin."""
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
    prior_splice_path = repo / PRIOR_SPLICE_RELPATH
    prior_comp_path = repo / PRIOR_COMPOSITION_RELPATH
    instrument_path = Path(__file__).resolve()

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": "python -m evaluation.fast_mvp_splice_min_budget_benchmark",
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "k_reference": K_REFERENCE,
        "arms": list(ARM_LABELS),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "no_new_thresholds": True,
        "no_budget_bar_set": True,
        "no_universal_174k_benchmarks": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "owner_decision_required": False,
        "claim_ceiling": CLAIM_CEILING,
        "no_174k_benchmark_rerun_note": NO_174K,
        "numeric_environment": numeric_environment(),
        "controls": [], "cells": [], "questions": [],
        "arm_k_star": {}, "per_question_k_star": {},
        "k20_boundary": {},
        "reported_only": {},
        "rehash_before_execution": {}, "rehash_after_execution": {},
    }

    # ---- freeze/pin check --------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
        instr_sha = sha256_file(instrument_path)
        freeze = json.loads(freeze_path.read_text(encoding="utf-8")) \
            if freeze_path.is_file() else None
    except (OSError, ValueError) as exc:
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"pin file unreadable: {exc}"
        return EXIT_NOT_MEASURED, record

    freeze_pins = (freeze or {}).get("pins") or {}
    hyp_pinned = freeze_pins.get("hypothesis_sha256")
    instr_pinned = freeze_pins.get("instrument_sha256")
    spec_pinned_ok = spec_sha == SPEC_SHA256
    hyp_pinned_ok = bool(hyp_pinned) and hyp_sha == hyp_pinned
    instr_pinned_ok = bool(instr_pinned) and instr_sha == instr_pinned

    record["rehash_before_execution"] = {
        "hypothesis_sha256": hyp_sha, "spec_sha256": spec_sha,
        "instrument_sha256": instr_sha,
        "spec_matches_pin": spec_pinned_ok,
        "hypothesis_matches_freeze_pin": hyp_pinned_ok,
        "instrument_matches_freeze_pin": instr_pinned_ok,
        "freeze_record_present": freeze_path.is_file(),
        "freeze_pins": freeze_pins,
    }
    if not (spec_pinned_ok and hyp_pinned_ok and instr_pinned_ok):
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = ("a pinned file (spec/hypothesis/instrument) does not "
                           "match its freeze digest")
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
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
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
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"product import failed: {product_import_error}"
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record

    # ---- offline replay ------------------------------------------------ #
    try:
        cells, replay_meta = replay_cells(spec, cache_dir)
    except Exception as exc:
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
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

    cells_b, _ = replay_cells(spec, cache_dir)
    c4_replay = all(
        [r["decision_id"] for r in a["rows"]] ==
        [r["decision_id"] for r in b["rows"]]
        for a, b in zip(cells, cells_b))

    try:
        prior_splice = json.loads(prior_splice_path.read_text(encoding="utf-8"))
        prior_splice_sha = sha256_file(prior_splice_path)
    except Exception:
        prior_splice, prior_splice_sha = None, None
    try:
        prior_comp = json.loads(prior_comp_path.read_text(encoding="utf-8"))
        prior_comp_sha = sha256_file(prior_comp_path)
    except Exception:
        prior_comp, prior_comp_sha = None, None

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []
    c13_bad: list[str] = []
    c14_bad: list[str] = []

    # arm -> slug -> lang -> {gt: depth} (over the QUESTION required set)
    arm_lang_depth: dict[str, dict[str, dict[str, dict[str, int | None]]]] = {
        arm: {} for arm in ARM_LABELS}

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        relevant_ids = [str(x) for x in (question.get("authority_ids") or [])]

        # pass 1: per-language B/C reaches -> required sets; keep orders/indices
        req_by_lang: dict[str, set[str]] = {}
        lang_ctx: dict[str, dict[str, Any]] = {}
        for lang in frozen.LANGUAGES:
            bkey = f"baseline:{slug}:{lang}"
            ckey = f"counter:{slug}:{lang}"
            bcell = by_key[bkey]
            ccell = by_key[ckey]
            mcell, merge_meta = merged_cell(bcell, ccell, query=bcell["query"])

            b_order, b_ids, _ = rerank_order(rerank, bcell)
            c_order, c_ids, _ = rerank_order(rerank, ccell)
            m_order, m_ids, _ = rerank_order(rerank, mcell)
            _, b_ids2, _ = rerank_order(rerank, bcell)
            _, c_ids2, _ = rerank_order(rerank, ccell)
            _, m_ids2, _ = rerank_order(rerank, mcell)
            reranker_deterministic = (
                reranker_deterministic
                and b_ids == b_ids2 and c_ids == c_ids2 and m_ids == m_ids2)

            b_ctr, _ = reach_and_present(counter_ids, bcell["rows"],
                                         b_order, K_REFERENCE)
            b_rel, _ = reach_and_present(relevant_ids, bcell["rows"],
                                         b_order, K_REFERENCE)
            c_ctr, _ = reach_and_present(counter_ids, ccell["rows"],
                                         c_order, K_REFERENCE)
            req = set(b_ctr) | set(c_ctr) | set(b_rel)
            req_by_lang[lang] = req

            # arm orders over the merged pool (the pool every arm indexes)
            m_index = presence_index(mcell["rows"])
            orders: dict[str, list[int]] = {"M": m_order}
            for (mode, base) in SPLICE_FAMILIES:
                label = f"{mode}_{base}"
                base_ids = m_ids if base == "M" else b_ids
                s_ids = splice_ids(base_ids, c_ids, mode, INF_RANK)
                merged_id_set = {str(r.get("decision_id") or "")
                                 for r in mcell["rows"]}
                if (len(set(s_ids)) != len(s_ids)
                        or any(not x for x in s_ids)
                        or any(x not in merged_id_set for x in s_ids)):
                    c14_bad.append(f"{label}:{slug}:{lang}")
                orders[label] = ids_to_pool_order(s_ids, mcell["rows"])

            for arm in ARM_LABELS:
                if len(set(orders[arm])) != len(orders[arm]):
                    c14_bad.append(f"{arm}-duprows:{slug}:{lang}")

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
                        "product_rank": (None if ANCHOR_ID not in reranked_ids
                                         else reranked_ids.index(ANCHOR_ID) + 1),
                    })

            any_present = any_present or bool(req) or bool(
                reach_and_present(counter_ids, mcell["rows"],
                                  list(range(len(mcell["rows"]))),
                                  len(mcell["rows"]) + 1)[1])

            lang_ctx[lang] = {
                "bcell": bcell, "ccell": ccell, "mcell": mcell,
                "m_index": m_index, "orders": orders,
                "b_ctr": b_ctr, "b_rel": b_rel, "c_ctr": c_ctr,
                "merge_meta": merge_meta,
            }
            cell_records.append({
                "query_key": bkey, "slug": slug, "language": lang,
                "n_baseline": len(bcell["rows"]),
                "n_counter": len(ccell["rows"]),
                "n_merged": len(mcell["rows"]),
                "B_counter_reached_k20": sorted(b_ctr),
                "B_relevant_reached_k20": sorted(b_rel),
                "C_counter_reached_k20": sorted(c_ctr),
                "required_k20": sorted(req),
                "merged_meta": merge_meta,
            })

        # question-level required set = union over languages
        required_q: set[str] = set()
        for s in req_by_lang.values():
            required_q |= s

        # C13: each language's required ids must be present in that language's
        # merged-pool index (the pool the M and splice arms draw from), and the
        # question-level required set must be present in at least one pool.
        present_anywhere: set[str] = set()
        for lang, ctx in lang_ctx.items():
            for gid in sorted(req_by_lang[lang]):
                if not ctx["m_index"].get(frozen.alnum_core(gid)):
                    c13_bad.append(f"{gid}:{slug}:{lang}")
                else:
                    present_anywhere.add(gid)
        for gid in sorted(required_q):
            if gid not in present_anywhere:
                c13_bad.append(f"{gid}:{slug}:absent_all_pools")

        # pass 2: depths of the QUESTION required set under every arm/lang
        per_arm_q: dict[str, Any] = {}
        k20_flags: dict[str, Any] = {}
        for arm in ARM_LABELS:
            per_lang_depth: dict[str, dict[str, int | None]] = {}
            for lang, ctx in lang_ctx.items():
                per_lang_depth[lang] = depth_of(
                    sorted(required_q), ctx["m_index"], ctx["orders"][arm])
            arm_lang_depth[arm][slug] = per_lang_depth
            res = question_depth(required_q, per_lang_depth)
            per_arm_q[arm] = res
            k20_flags[arm] = {
                "satisfies_both_at_k20":
                    satisfies_at(required_q, per_lang_depth, K_REFERENCE),
                "required": sorted(required_q),
            }
            # attach raw depths so C12 can re-verify exactness from published data
            per_arm_q[arm]["per_language_depth"] = per_lang_depth

        question_records.append({
            "slug": slug,
            "n_known_counter_ids": len(counter_ids),
            "known_counter_ids": counter_ids,
            "n_authority_ids": len(relevant_ids),
            "authority_ids": relevant_ids,
            "required_k20_union": sorted(required_q),
            "required_k20_by_language": {l: sorted(s)
                                         for l, s in req_by_lang.items()},
            "per_arm": per_arm_q,
            "k20_flags": k20_flags,
        })

    # ---- arm-level k* --------------------------------------------------- #
    _SUMMARY_KEYS = ("k_star", "reason", "unreachable_ids",
                     "binding_id", "binding_depth")

    def _summary(arm: str, slug: str) -> dict[str, Any]:
        res = next(q for q in question_records if q["slug"] == slug)
        return {k: v for k, v in res["per_arm"][arm].items()
                if k in _SUMMARY_KEYS}

    arm_k_star: dict[str, Any] = {}
    for arm in ARM_LABELS:
        per_q = {slug: _summary(arm, slug) for slug in frozen.SLUG_ORDER}
        arm_k_star[arm] = k_star_of(per_q)
        arm_k_star[arm]["per_question"] = per_q

    # ---- C11 k=20 boundary reproduction -------------------------------- #
    c11_bad: list[str] = []
    boundary_detail: dict[str, Any] = {
        "prior_splice_present": prior_splice is not None,
        "prior_splice_sha256": prior_splice_sha,
        "prior_composition_present": prior_comp is not None,
        "prior_composition_sha256": prior_comp_sha,
        "prior_composition_sha_matches_pin":
            prior_comp_sha == PRIOR_COMPOSITION_SHA256,
        "splice_flags": {}, "composition_reach": {},
    }
    if prior_splice is None:
        c11_bad.append("prior_splice_record_missing")
    else:
        committed = {r.get("family"): r
                     for r in prior_splice.get("splice_frontier", [])}
        for arm in SPLICE_LABELS:
            row = committed.get(arm)
            if row is None:
                c11_bad.append(f"{arm}:missing_in_prior_splice_frontier")
                continue
            for slug in frozen.SLUG_ORDER:
                pq = (row.get("per_question") or {}).get(slug) or {}
                want_rec = bool(pq.get("recover_counter"))
                want_no_ctr = bool(pq.get("noharm_counter"))
                want_no_rel = bool(pq.get("noharm_relevant"))
                want_both = want_rec and want_no_ctr and want_no_rel
                got = next(q for q in question_records
                           if q["slug"] == slug)["k20_flags"][arm][
                               "satisfies_both_at_k20"]
                boundary_detail["splice_flags"][f"{arm}:{slug}"] = {
                    "committed_recover_counter": want_rec,
                    "committed_noharm_counter": want_no_ctr,
                    "committed_noharm_relevant": want_no_rel,
                    "committed_both": want_both,
                    "this_run_satisfies_both_at_k20": got,
                }
                if want_both != got:
                    c11_bad.append(f"{arm}:{slug}:both_flag")
    if prior_comp is None or prior_comp_sha != PRIOR_COMPOSITION_SHA256:
        c11_bad.append("prior_composition_missing_or_sha_drift")
    else:
        prior_q = {q["slug"]: q for q in prior_comp.get("questions", [])}
        for slug in frozen.SLUG_ORDER:
            if slug not in prior_q:
                c11_bad.append(f"{slug}:missing_in_prior_composition")
                continue
            want = set((prior_q[slug].get("reach_union") or {})
                       .get("M_merged_product_user_query", []))
            got_m: set[str] = set()
            for lang in frozen.LANGUAGES:
                ckey = f"counter:{slug}:{lang}"
                bkey = f"baseline:{slug}:{lang}"
                bcell, ccell = by_key[bkey], by_key[ckey]
                mcell, _ = merged_cell(bcell, ccell, query=bcell["query"])
                m_order, _m_ids, _ = rerank_order(rerank, mcell)
                cids = [str(c["id"]) for c in
                        questions[slug].get("known_counter_ids") or []]
                r, _ = reach_and_present(cids, mcell["rows"], m_order,
                                         K_REFERENCE)
                got_m |= r
            boundary_detail["composition_reach"][slug] = {
                "committed_M_counter_reach": sorted(want),
                "this_run_M_counter_reach": sorted(got_m),
            }
            if want != got_m:
                c11_bad.append(f"{slug}:M_counter_reach")
    record["k20_boundary"] = boundary_detail
    c11_ok = not c11_bad

    # ---- controls ------------------------------------------------------- #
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
        n_cells=len(cells),
        n_from_cache=sum(1 for c in cells if c["from_cache"])))

    # C9 metric liveness: empty reaches nothing; present-first oracle reaches
    # every present counter id, for B, C and M.
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        cids = [str(c["id"]) for c in
                questions[slug].get("known_counter_ids") or []]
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
                empty_reach, _ = reach_and_present(cids, rows, [],
                                                   K_REFERENCE)
                if empty_reach:
                    empty_ok = False
                cores = {frozen.alnum_core(g) for g in cids}
                present_idx = [i for i, r in enumerate(rows)
                               if cores & gates.row_cores(r)]
                absent_idx = [i for i in range(len(rows))
                              if i not in set(present_idx)]
                o_reach, o_present = reach_and_present(
                    cids, rows, present_idx + absent_idx, len(rows) + 1)
                oracle_union |= o_reach
                present_union |= o_present
            if not empty_ok or oracle_union != present_union:
                c9_bad.append(f"{channel}:{slug}")
    record["controls"].append(_gate(
        "C9_metric_liveness", not c9_bad,
        "" if not c9_bad else f"empty/oracle liveness failed for {c9_bad}",
        offenders=c9_bad))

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

    record["controls"].append(_gate(
        "C11_k20_boundary_reproduction", c11_ok,
        "" if c11_ok else
        f"k=20 re-evaluation disagrees with the committed frontiers for "
        f"{c11_bad}",
        offenders=c11_bad,
        prior_splice_sha256=prior_splice_sha,
        prior_composition_sha256=prior_comp_sha))

    # C12 k* exactness (recomputed from the published per-language depths)
    c12_bad: list[str] = []
    for q in question_records:
        slug = q["slug"]
        required = set(q["required_k20_union"])
        for arm in ARM_LABELS:
            res = q["per_arm"][arm]
            per_lang = res.get("per_language_depth") or {}
            ks = res.get("k_star")
            if ks is None:
                if not required:
                    c12_bad.append(f"{arm}:{slug}:null_without_required")
                elif not res.get("unreachable_ids"):
                    c12_bad.append(f"{arm}:{slug}:null_without_unreachable")
                else:
                    # genuinely absent from all three language pools
                    for gid in res["unreachable_ids"]:
                        carried = any(
                            (per_lang.get(lang) or {}).get(gid) is not None
                            for lang in frozen.LANGUAGES)
                        if carried:
                            c12_bad.append(f"{arm}:{slug}:null_but_carried:{gid}")
                continue
            if not satisfies_at(required, per_lang, ks):
                c12_bad.append(f"{arm}:{slug}:not_satisfied_at_kstar")
            if ks > 1 and satisfies_at(required, per_lang, ks - 1):
                c12_bad.append(f"{arm}:{slug}:satisfied_before_kstar")
            # binding id must attain k*
            bid = res.get("binding_id")
            if bid is not None:
                bdepth = min((per_lang.get(lang) or {}).get(bid)
                             for lang in frozen.LANGUAGES
                             if (per_lang.get(lang) or {}).get(bid) is not None)
                if bdepth != ks:
                    c12_bad.append(f"{arm}:{slug}:binding_depth_mismatch")
    record["controls"].append(_gate(
        "C12_kstar_exactness", not c12_bad,
        "" if not c12_bad else f"k* exactness violated for {c12_bad}",
        offenders=c12_bad))

    record["controls"].append(_gate(
        "C13_required_id_pool_presence", not c13_bad,
        "" if not c13_bad else
        f"required ids absent from the merged pool index for {c13_bad}",
        offenders=c13_bad))

    record["controls"].append(_gate(
        "C14_arm_membership", not c14_bad,
        "" if not c14_bad else
        f"arm membership/uniqueness violated for {c14_bad}",
        offenders=c14_bad,
        rule="ordered row indices unique and drawn only from the arm's pool"))

    dup_gates = [gates.unique_ids(q, accepted_record)
                 for q in questions.values()]
    dup_ok = all(g["passed"] for g in dup_gates)
    record["controls"].append(_gate(
        "C8_duplicates_reported_only", dup_ok,
        "REPORTED_ONLY: duplicate alnum-core ids are a known property of this "
        "frozen cache and affect every arm; they cannot favour an arm in a "
        "relative depth claim",
        duplicate_gates=dup_gates, reported_only=True))

    # ---- pins after ----------------------------------------------------- #
    record["rehash_after_execution"] = {
        "spec_sha256": sha256_file(spec_path),
        "hypothesis_sha256": sha256_file(hyp_path),
        "instrument_sha256": sha256_file(instrument_path),
        "spec_unchanged": sha256_file(spec_path) == SPEC_SHA256,
        "hypothesis_unchanged": sha256_file(hyp_path) == hyp_sha,
        "instrument_unchanged": sha256_file(instrument_path) == instr_sha,
        "product_mount_head_after": mount_head(mount),
    }
    pins_ok = (record["rehash_after_execution"]["spec_unchanged"]
               and record["rehash_after_execution"]["hypothesis_unchanged"]
               and record["rehash_after_execution"]["instrument_unchanged"]
               and record["rehash_after_execution"]["product_mount_head_after"]
               == record["product_mount_head"])
    record["controls"].append(_gate(
        "C7_pins_before_after", pins_ok,
        "" if pins_ok else
        "a pinned file or the product mount head moved during the run",
        before=record["rehash_before_execution"],
        after=record["rehash_after_execution"]))

    # ---- assemble ------------------------------------------------------- #
    record["cells"] = cell_records
    record["questions"] = question_records
    record["arm_k_star"] = arm_k_star
    record["per_question_k_star"] = {
        arm: {slug: _summary(arm, slug) for slug in frozen.SLUG_ORDER}
        for arm in ARM_LABELS}

    finite = {a: v["k_star"] for a, v in arm_k_star.items()
              if v["k_star"] is not None}
    smallest_arm = min(finite, key=lambda a: finite[a]) if finite else None
    record["reported_only"] = {
        "smallest_finite_k_star_arm": smallest_arm,
        "smallest_finite_k_star": (finite[smallest_arm]
                                   if smallest_arm else None),
        "arms_with_unreachable_required_id": sorted(
            a for a, v in arm_k_star.items() if v["k_star"] is None),
        "binding_ids_observed": {
            arm: {slug: _summary(arm, slug).get("binding_id")
                  for slug in frozen.SLUG_ORDER}
            for arm in ARM_LABELS},
        "note": "reported-only: no threshold, budget bar or serve rule is "
                "derived from these numbers",
    }

    blocking_controls = (
        c1["passed"] and c2["passed"] and c3["passed"] and c4["passed"]
        and c5_ok and c6_ok and not c9_bad and pins_ok and anchor_present
        and c11_ok and not c12_bad and not c13_bad and not c14_bad)
    failed = [c["gate"] for c in record["controls"]
              if c["gate"].startswith("C") and c["passed"] is False
              and c["gate"] not in REPORTED_ONLY_GATES]

    if not blocking_controls:
        if not c11_ok:
            record["verdict"] = "NOT_MEASURED_BOUNDARY_DISAGREES"
        else:
            record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    elif not any_present:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    elif smallest_arm is not None and finite[smallest_arm] <= K_REFERENCE:
        record["verdict"] = "SOME_ARM_MEETS_BOTH_AT_K20"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
    else:
        record["verdict"] = "MIN_BUDGET_EXCEEDS_K20_ALL_ARMS"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []

    # frozen hypotheses, evaluated from the published numbers only
    all_gt20 = all(v["k_star"] is None or v["k_star"] > K_REFERENCE
                   for v in arm_k_star.values())
    shipped = arm_k_star.get("M", {})
    shipped_gt20 = shipped.get("k_star") is None or \
        shipped["k_star"] > K_REFERENCE
    shipped_binding = None
    if shipped_gt20:
        pq = shipped.get("per_question") or {}
        # the binding id of the deepest M question
        deep = max(
            ((slug, v) for slug, v in pq.items() if v.get("k_star") is not None),
            key=lambda kv: kv[1]["k_star"], default=(None, None))
        shipped_binding = deep[1].get("binding_id") if deep[1] else None
    splice_petty = {
        arm: (next(q for q in question_records
                   if q["slug"] == "petty-theft-dismissal")["per_arm"][arm])
        for arm in SPLICE_LABELS}
    splice_binding_is_traded = all(
        v.get("binding_id") == "ar_gerichte_KG_ARGVP_2005_3462"
        for v in splice_petty.values())
    record["hypothesis_evaluation"] = {
        "H_kstar_gt_k20": {
            "holds": all_gt20,
            "falsified_by": (None if all_gt20 else
                             sorted(a for a, v in arm_k_star.items()
                                    if v.get("k_star") is not None
                                    and v["k_star"] <= K_REFERENCE)),
        },
        "H_shipped_depth": {
            "holds": bool(shipped_gt20 and shipped_binding in (
                "bge_BGE_117_II_415", "so_gerichte_BKBES.2026.74")),
            "shipped_k_star": shipped.get("k_star"),
            "binding_id": shipped_binding,
            "expected_binding_in": ["bge_BGE_117_II_415",
                                    "so_gerichte_BKBES.2026.74"],
        },
        "H_splice_depth": {
            "holds": bool(shipped_gt20 is not None and
                          all(v.get("k_star") is not None
                              and v["k_star"] > K_REFERENCE
                              for v in splice_petty.values())
                          and splice_binding_is_traded),
            "petty_binding_ids": {a: v.get("binding_id")
                                  for a, v in splice_petty.items()},
            "expected_binding": "ar_gerichte_KG_ARGVP_2005_3462",
        },
        "note": ("hypotheses are reported, never used to choose the verdict; "
                 "the verdict rule is the frozen precedence order only"),
    }

    record["claim"] = {
        "rule": "boundary disagreement -> vacuous -> some arm meets both at "
                "k=20 (exit 0) -> no arm does (exit 1)",
        "k_reference": K_REFERENCE,
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "authority_ids_total": relevant_total,
        "any_frozen_id_present": any_present,
        "arm_k_star_headline": {
            a: {"k_star": v["k_star"],
                "binding_question": v["binding_question"],
                "binding_id": v["binding_id"]}
            for a, v in arm_k_star.items()},
        "smallest_finite_k_star_arm": smallest_arm,
        "smallest_finite_k_star": (finite[smallest_arm]
                                   if smallest_arm else None),
        "satisfies_both_at_k20": {
            a: {slug: (next(q for q in question_records
                            if q["slug"] == slug)["k20_flags"][a]
                       ["satisfies_both_at_k20"])
                for slug in frozen.SLUG_ORDER}
            for a in ARM_LABELS},
        "verdict": record.get("verdict"),
    }

    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(
        1 for c in record["controls"] if c["passed"] is True)
    record["no_174k_benchmark_rerun"] = True
    return record["exit_code"], record


def _emit(out: Path | None, record: dict) -> None:
    if out is None:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True,
                              ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--product-root", default=None)
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    out = args.out or (args.repo / "results" / "evaluation"
                       / "fast_mvp_splice_min_budget_benchmark"
                       / f"{args.run_id}.json")
    code, record = run(str(args.run_id), out, args.product_root, args.repo)
    _emit(out, record)
    print(json.dumps({"verdict": record.get("verdict"),
                      "exit_code": record.get("exit_code"),
                      "out": str(out),
                      "arm_k_star": {a: v.get("k_star")
                                     for a, v in
                                     (record.get("arm_k_star") or {}).items()},
                      "failed_controls": record.get("failed_controls")},
                     ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
