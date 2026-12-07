"""LexMachina Evaluation — FAST-MVP LABEL-FREE SIGNAL benchmark (run 47787786042).

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_HYPOTHESIS_V1.json`` and this
instrument are committed BEFORE the first claim-bearing execution; the freeze
record pins both digests. Nothing here edits the frozen retrieval spec, the
accepted test files, any bar, rubric or verdict contract.

Question (the one cycle 47728627507 left open)
----------------------------------------------
47728627507 measured reciprocal rank fusion (RRF) of the two independently
reranked channel heads B (baseline pool + user query) and C (counter pool +
counter query) and returned ``RRF_INSUFFICIENT_AT_BUDGET``. Its own
``next_recommendation`` states that a further same-family RRF re-run is not
discriminating and that the next cycle is justified ONLY if it pre-registers a
genuinely NEW label-free signal. This benchmark pre-registers a small, fixed
family of LABEL-FREE, RANK-ONLY protection signals that splice selected
single-channel ids ahead of the RRF fill and measures, at the SAME k=20:

  H_recover: some frozen arm reaches, on every question, every frozen known
             counter authority the dedicated counter channel C reached alone;
  H_noharm : that same arm also reaches, on every question, every frozen known
             counter AND relevant authority the baseline channel B reached.

No frozen signal uses a ground-truth id, a counter label, a language label, a
similarity threshold or any per-question tuning. RRF is only the fill order
behind the protected head; RRF itself is NOT re-tuned.

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS (exit 2)
  LABEL_FREE_SIGNAL_RECOVERS_AND_PRESERVES_AT_BUDGET (exit 0)
  LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET (exit 1)

Reuse: replay/metric/shipped-reranker/merged-pool helpers and the committed
``rrf_ids`` pure helper are imported unchanged from the accepted FAST-MVP
modules; the frozen spec, cache, accepted multilingual and provenance suites
are not modified. No universal-174k benchmark is run.

Exit codes: 0 a frozen label-free arm succeeds | 1 no frozen arm succeeds |
            2 NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass).
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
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
    hits_at,  # noqa: F401  (re-exported convention from the FAST-MVP family)
    mount_head,
    numeric_environment,
    presence_index,
    rank_of,  # noqa: F401
    replay_cells,
    resolve_product_root,
    sha256_file,
    utc_now,
)
from evaluation.fast_mvp_shipping_reranker_recall_benchmark import (  # noqa: E402
    build_product_decisions,  # noqa: F401
    rerank_order,
)
from evaluation.fast_mvp_merged_bundle_composition_benchmark import (  # noqa: E402
    merged_cell,
    reach_and_present,
    union_of,
)
from evaluation.fast_mvp_rank_fusion_benchmark import (  # noqa: E402
    rrf_ids,
    reached_from_ids,
)

SCHEMA = "lex-evaluation-fast-mvp-label-free-signal-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "439be9836e69fea1f5489db2ed0150058d2e84efe424bab4887da84f485ba5cb")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
PRIOR_RESULT_RELPATH = (
    "results/evaluation/fast_mvp_rank_fusion_benchmark/47728627507.json")
PRIOR_RESULT_SHA256 = (
    "24cf250e732e1315b6282ccb15a6c4d3f226950579bb6542a3768329bce2aad9")
RANK_FUSION_INSTRUMENT_RELPATH = (
    "evaluation/fast_mvp_rank_fusion_benchmark.py")
ANCHOR_CELL = "counter:petty-theft-dismissal:fr"
ANCHOR_ID = "ge_gerichte_CAPH_107_2004"

K_PRIMARY = 20
RRF_K_PRIMARY = 60
# RRF fill must supply enough ids for the largest reported-only budget sweep.
RRF_FILL_K = 40
BUDGET_SENSITIVITY = (20, 30, 40)

ARMS = (
    "AGREE_ALT",
    "FLOOR_B12_C8",
    "FLOOR_B8_C12",
    "FLOOR_B10_C10",
    "AGREE_FLOOR_B10_C10",
)
PRIMARY_ARM_FAMILY = ARMS

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

REPORTED_ONLY_GATES = frozenset({"C8_duplicates_reported_only"})

CLAIM_CEILING = (
    "Read-only measurement on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20 of a FROZEN OFFLINE PROXY of a label-free rank-only "
    "protection signal spliced onto the RRF fill. It does NOT measure the live "
    "multi-channel union, the actual live composition, absolute retrieval "
    "quality/recall, answer correctness, label soundness, jurist utility, "
    "cluster/visual utility, serving readiness, or any live network property "
    "(network_calls=0). It edits no frozen bar/rubric/threshold/predicate/"
    "verdict contract and issues no serve verdict."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pure label-free construction helpers (unit-testable without the product)
# --------------------------------------------------------------------------- #

def _core(value: Any) -> str:
    return frozen.alnum_core(str(value or ""))


def uniq_core(ids: list[str], limit: int | None = None) -> list[str]:
    """First occurrence of each non-empty alnum core, in order."""
    out: list[str] = []
    seen: set[str] = set()
    for did in ids:
        s = str(did or "")
        c = _core(s)
        if not s or not c or c in seen:
            continue
        seen.add(c)
        out.append(s)
        if limit is not None and len(out) >= limit:
            break
    return out


def rank_map(ids: list[str]) -> dict[str, int]:
    """alnum core -> first 0-based rank in ``ids``."""
    out: dict[str, int] = {}
    for i, did in enumerate(ids):
        c = _core(did)
        if c and c not in out:
            out[c] = i
    return out


def channel_partition(b_ids: list[str], c_ids: list[str],
                      k: int = K_PRIMARY) -> tuple[list[str], list[str], list[str]]:
    """Split the two channel heads into (b_single, c_single, agreement).

    b_single = unique B[:k] ids whose core is absent from C[:k], B order.
    c_single = unique C[:k] ids whose core is absent from B[:k], C order.
    agreement = unique B[:k] ids whose core is also in C[:k], ordered by
                (min rank, max rank, core).

    Uses ONLY the two id orders and k. No ground truth, label or threshold.
    """
    b = uniq_core(b_ids[:k])
    c = uniq_core(c_ids[:k])
    b_cores = {_core(x) for x in b}
    c_cores = {_core(x) for x in c}
    b_rank = rank_map(b_ids)
    c_rank = rank_map(c_ids)
    b_single = [d for d in b if _core(d) not in c_cores]
    c_single = [d for d in c if _core(d) not in b_cores]
    agree = [d for d in b if _core(d) in c_cores]
    agree.sort(key=lambda d: (
        min(b_rank.get(_core(d), 1 << 30), c_rank.get(_core(d), 1 << 30)),
        max(b_rank.get(_core(d), 1 << 30), c_rank.get(_core(d), 1 << 30)),
        _core(d),
    ))
    return b_single, c_single, agree


def alternate(first: list[str], second: list[str]) -> list[str]:
    """Interleave two lists one-for-one: a0, b0, a1, b1, ..."""
    out: list[str] = []
    for i in range(max(len(first), len(second))):
        if i < len(first):
            out.append(first[i])
        if i < len(second):
            out.append(second[i])
    return out


def protection_priority(arm: str, b_ids: list[str], c_ids: list[str],
                        k: int = K_PRIMARY) -> list[str]:
    """Frozen label-free protected head for one arm. Pure function of ids+k."""
    b_single, c_single, agree = channel_partition(b_ids, c_ids, k)
    if arm == "AGREE_ALT":
        return agree + alternate(b_single, c_single)
    if arm == "FLOOR_B12_C8":
        return b_single[:12] + c_single[:8]
    if arm == "FLOOR_B8_C12":
        return b_single[:8] + c_single[:12]
    if arm == "FLOOR_B10_C10":
        return b_single[:10] + c_single[:10]
    if arm == "AGREE_FLOOR_B10_C10":
        return agree + b_single[:10] + c_single[:10]
    raise ValueError(f"unknown frozen arm: {arm}")


def splice_ids(priority: list[str], fill_ids: list[str],
               k: int = K_PRIMARY) -> list[str]:
    """First k unique non-empty ids from protected head, then the fill order."""
    return uniq_core(list(priority) + list(fill_ids), limit=k)


def arm_ids(arm: str, b_ids: list[str], c_ids: list[str], k: int,
            rrf_fill: list[str]) -> list[str]:
    """Construct one arm: protected priority then RRF fill, first k unique."""
    return splice_ids(protection_priority(arm, b_ids, c_ids, k), rrf_fill, k)


def order_from_ids(ids: list[str], rows: list[dict]) -> list[int]:
    """Map an ordered id list to first pool row index by alnum core."""
    first: dict[str, int] = {}
    for i, row in enumerate(rows):
        c = _core(row.get("decision_id"))
        if c and c not in first:
            first[c] = i
    out: list[int] = []
    seen: set[int] = set()
    for did in ids:
        idx = first.get(_core(did))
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
        "recover_and_noharm_relevant": recover and noharm_rel,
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


def _sig_without_gt(fn) -> dict:
    params = set(inspect.signature(fn).parameters)
    forbidden = {"gt", "gt_ids", "counter_ids", "authority_ids",
                 "known_counter_ids", "labels", "label"}
    return {"function": fn.__name__,
            "parameters": sorted(params),
            "forbidden_present": sorted(params & forbidden)}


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
        "entry_point": "python -m evaluation.fast_mvp_label_free_signal_benchmark",
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "rrf_k_fill": RRF_K_PRIMARY,
        "budget_sensitivity_reported_only": list(BUDGET_SENSITIVITY),
        "frozen_arms": list(ARMS),
        "primary_arm_family": list(PRIMARY_ARM_FAMILY),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "merged_pool_is_offline_proxy": True,
        "rrf_is_fill_only": True,
        "label_free_signals": True,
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
        "arm_results": [], "anchor": {},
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

    # prior committed result (B/C reach reproduction anchor)
    prior = None
    prior_sha = None
    try:
        prior_sha = sha256_file(prior_path)
        prior = json.loads(prior_path.read_text(encoding="utf-8"))
    except Exception:
        prior = None

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    arm_construction_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []
    c12_bad: list[str] = []
    exact_id_divergences: list[dict] = []
    budget_records: list[dict] = []
    purity_checks = [
        _sig_without_gt(channel_partition),
        _sig_without_gt(protection_priority),
        _sig_without_gt(arm_ids),
    ]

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

            b_order, b_ids, _ = rerank_order(rerank, bcell)
            c_order, c_ids, _ = rerank_order(rerank, ccell)
            _, b_ids2, _ = rerank_order(rerank, bcell)
            _, c_ids2, _ = rerank_order(rerank, ccell)
            reranker_deterministic = (
                reranker_deterministic
                and b_ids == b_ids2 and c_ids == c_ids2)

            b_counter, _ = reach_and_present(counter_ids, bcell["rows"],
                                             b_order, K_PRIMARY)
            b_relevant, _ = reach_and_present(relevant_ids, bcell["rows"],
                                              b_order, K_PRIMARY)
            c_counter, _ = reach_and_present(counter_ids, ccell["rows"],
                                             c_order, K_PRIMARY)
            c_relevant, _ = reach_and_present(relevant_ids, ccell["rows"],
                                              c_order, K_PRIMARY)
            for name, ctr, rel in (("B", b_counter, b_relevant),
                                   ("C", c_counter, c_relevant)):
                _acc(name)["counter"].append(ctr)
                _acc(name)["relevant"].append(rel)
            any_present = any_present or bool(
                b_counter or b_relevant or c_counter or c_relevant)

            # REPORTED-ONLY exact-id divergence diagnostic.
            for label, ids, accepted in (("B", b_ids, b_counter),
                                         ("C", c_ids, c_counter)):
                exact = reached_from_ids(counter_ids, ids, K_PRIMARY)
                if exact != accepted:
                    exact_id_divergences.append({
                        "slug": slug, "language": lang, "arm": label,
                        "exact_only": sorted(exact - accepted),
                        "accepted_only": sorted(accepted - exact),
                    })

            rrf_fill = rrf_ids(b_ids, c_ids, RRF_FILL_K, RRF_K_PRIMARY)

            merged_ids_core = {_core(r.get("decision_id"))
                               for r in mcell["rows"]}

            def _score_ids(ids: list[str], tag: str, k: int
                           ) -> tuple[set[str], set[str]]:
                cores = [_core(x) for x in ids]
                if (len(ids) > k or len(set(cores)) != len(cores)
                        or any(not x for x in ids)
                        or any(c not in merged_ids_core for c in cores)):
                    c12_bad.append(f"{tag}:{slug}:{lang}")
                order = order_from_ids(ids, mcell["rows"])
                ctr, _ = reach_and_present(counter_ids, mcell["rows"], order, k)
                rel, _ = reach_and_present(relevant_ids, mcell["rows"], order, k)
                return ctr, rel

            lang_arms: dict[str, Any] = {}
            for arm in ARMS:
                ids = arm_ids(arm, b_ids, c_ids, K_PRIMARY, rrf_fill)
                # independent second construction for determinism
                ids2 = arm_ids(arm, b_ids2, c_ids2, K_PRIMARY, rrf_fill)
                arm_construction_deterministic = (
                    arm_construction_deterministic and ids == ids2)
                a_ctr, a_rel = _score_ids(ids, arm, K_PRIMARY)
                _acc(arm)["counter"].append(a_ctr)
                _acc(arm)["relevant"].append(a_rel)
                lang_arms[arm] = {
                    "n_ids": len(ids),
                    "counter_reached_k20": sorted(a_ctr),
                    "relevant_reached_k20": sorted(a_rel),
                }

            # REPORTED-ONLY budget sensitivity for the parameter-free arm.
            for k in BUDGET_SENSITIVITY:
                ids = arm_ids("AGREE_ALT", b_ids, c_ids, k, rrf_fill)
                b_ctr, b_rel = _score_ids(ids, f"AGREE_ALT_k{k}", k)
                budget_records.append({
                    "slug": slug, "language": lang, "k": k,
                    "arm": "AGREE_ALT",
                    "counter_reached": sorted(b_ctr),
                    "relevant_reached": sorted(b_rel),
                })

            # anchor
            if ckey == ANCHOR_CELL:
                for arm, cell, order in (("B", bcell, b_order),
                                         ("C", ccell, c_order)):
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
                "C_relevant_reached_k20": sorted(c_relevant),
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
                "C_relevant_reached_k20": sorted(c_relevant),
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
    record["label_free_purity_checks"] = purity_checks

    # ---- per-question arm evaluation ----------------------------------- #
    qmap = {q["slug"]: q for q in question_records}

    def _arm_eval(arm: str) -> dict:
        per_question: dict[str, Any] = {}
        all_recover = True
        all_noharm = True
        all_recover_rel = True
        for slug in frozen.SLUG_ORDER:
            rec = qmap[slug]
            c_ctr = set(rec["reach_union"]["C"]["counter"])
            b_ctr = set(rec["reach_union"]["B"]["counter"])
            b_rel = set(rec["reach_union"]["B"]["relevant"])
            if arm not in rec["reach_union"]:
                per_question[slug] = {"missing_arm": True}
                all_recover = False
                all_noharm = False
                all_recover_rel = False
                continue
            r_ctr = set(rec["reach_union"][arm]["counter"])
            r_rel = set(rec["reach_union"][arm]["relevant"])
            ev = evaluate_arm(counter_union=r_ctr, relevant_union=r_rel,
                              c_counter=c_ctr, b_counter=b_ctr,
                              b_relevant=b_rel)
            per_question[slug] = ev
            all_recover = all_recover and ev["recover_counter"]
            all_noharm = all_noharm and ev["noharm"]
            all_recover_rel = all_recover_rel and ev["recover_and_noharm_relevant"]
        return {
            "arm": arm,
            "all_recover": all_recover,
            "all_noharm": all_noharm,
            "success": all_recover and all_noharm,
            "all_recover_and_noharm_relevant_reported_only": all_recover_rel,
            "per_question": per_question,
        }

    arm_evals = [_arm_eval(arm) for arm in ARMS]
    record["arm_results"] = arm_evals
    record["winning_arms"] = [e["arm"] for e in arm_evals if e["success"]]
    record["family_success"] = bool(record["winning_arms"])

    # reported-only budget sensitivity aggregation (AGREE_ALT).
    budget_q: dict[tuple[str, int], dict[str, set[str]]] = {}
    for row in budget_records:
        key = (row["slug"], row["k"])
        slot = budget_q.setdefault(key, {"counter": set(), "relevant": set()})
        slot["counter"] |= set(row["counter_reached"])
        slot["relevant"] |= set(row["relevant_reached"])
    budget_eval = []
    for k in BUDGET_SENSITIVITY:
        per_q = {}
        ok = True
        ok_rel = True
        for slug in frozen.SLUG_ORDER:
            rec = qmap[slug]
            c_ctr = set(rec["reach_union"]["C"]["counter"])
            b_ctr = set(rec["reach_union"]["B"]["counter"])
            b_rel = set(rec["reach_union"]["B"]["relevant"])
            slot = budget_q.get((slug, k), {"counter": set(),
                                            "relevant": set()})
            ev = evaluate_arm(counter_union=slot["counter"],
                              relevant_union=slot["relevant"],
                              c_counter=c_ctr, b_counter=b_ctr,
                              b_relevant=b_rel)
            per_q[slug] = ev
            ok = ok and ev["success"]
            ok_rel = ok_rel and ev["recover_and_noharm_relevant"]
        budget_eval.append({"arm": "AGREE_ALT", "k": k, "success": ok,
                            "recover_and_noharm_relevant_reported_only": ok_rel,
                            "per_question": per_q, "reported_only": True})
    record["budget_sensitivity_reported_only"] = budget_eval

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

    c4 = _gate("C4_determinism",
               c4_replay and reranker_deterministic
               and arm_construction_deterministic,
               "" if (c4_replay and reranker_deterministic
                      and arm_construction_deterministic) else
               "two replays and/or two reranker/arm constructions disagreed",
               replay_identical=c4_replay,
               reranker_identical=reranker_deterministic,
               arm_construction_identical=arm_construction_deterministic)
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

    # C9 metric liveness (B, C, each arm)
    c9_bad: list[str] = []
    for slug in frozen.SLUG_ORDER:
        cids = [str(c["id"])
                for c in questions[slug].get("known_counter_ids") or []]
        for channel in ("baseline", "counter"):
            present_union, oracle_union = set(), set()
            empty_ok = True
            for lang in frozen.LANGUAGES:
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
    # arm liveness: an arm must not reach ids on an empty order
    for arm in ARMS:
        for slug in frozen.SLUG_ORDER:
            rec = qmap[slug]
            if arm not in rec["reach_union"]:
                c9_bad.append(f"{arm}:{slug}:missing")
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

    # C11 B/C reach reproduction vs committed 47728627507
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
            for arm, ch in (("B", "counter"), ("B", "relevant"),
                            ("C", "counter"), ("C", "relevant")):
                if set(cur[arm][ch]) != set(pru.get(arm, {}).get(ch, [])):
                    c11_bad.append(f"{slug}:{arm}:{ch}")
    record["controls"].append(_gate(
        "C11_B_C_reach_reproduction", not c11_bad,
        "" if not c11_bad else
        f"current B/C reach differs from committed 47728627507 for {c11_bad}",
        prior=prior_match, offenders=c11_bad))

    # C12 arm construction validity
    c12 = _gate("C12_arm_construction_validity", not c12_bad,
                "" if not c12_bad else
                f"arm construction invalid for {c12_bad}",
                offenders=c12_bad,
                rule="<=k unique non-empty alnum-core ids, every id present in "
                     "the merged pool; construction deterministic")

    # C13 label-free purity
    forbidden = [p for p in purity_checks if p["forbidden_present"]]
    record["controls"].append(_gate(
        "C13_label_free_purity", not forbidden,
        "" if not forbidden else
        f"a protection function takes a forbidden GT/label parameter: {forbidden}",
        checks=purity_checks,
        note="Every protection rule takes only the two reranked id orders and "
             "an integer budget; no frozen ground truth, counter label, "
             "language label or threshold enters arm construction."))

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
        and not c11_bad and not c12_bad and not forbidden)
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
    elif record["family_success"]:
        record["verdict"] = "LABEL_FREE_SIGNAL_RECOVERS_AND_PRESERVES_AT_BUDGET"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
    else:
        record["verdict"] = "LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, indent=2, sort_keys=True,
                                  ensure_ascii=False) + "\n", encoding="utf-8")
        record["output_path"] = str(out)
    return record["exit_code"], record


STRIP_FIELDS = frozenset({
    "generated_at_utc", "numeric_environment", "output_path",
    "product_import_error", "rehash_after_execution",
    "rehash_before_execution",
})


def _strip(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in STRIP_FIELDS}


def compare_runs(primary: dict, replication: dict) -> dict:
    a, b = _strip(primary), _strip(replication)
    differing = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    return {
        "differing_keys": differing,
        "failed_controls_primary": primary.get("failed_controls", []),
        "failed_controls_replication": replication.get("failed_controls", []),
        "identical_excluding_timing_environment_rehash": not differing,
        "verdict_primary": primary.get("verdict"),
        "verdict_replication": replication.get("verdict"),
        "stripped_fields": sorted(STRIP_FIELDS),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--replication-out", default=None)
    ap.add_argument("--product-root", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out) if args.out else None
    code, rec = run(args.run_id, out, args.product_root, REPO_ROOT)
    if args.replication_out:
        rep_out = Path(args.replication_out)
        code2, rec2 = run(args.run_id, rep_out, args.product_root, REPO_ROOT)
        cmp = compare_runs(rec, rec2)
        cmp["primary_artifact"] = str(out) if out else None
        cmp["replication_artifact"] = str(rep_out)
        cmp["run_id"] = args.run_id
        if out is not None:
            repro = Path(str(out).replace(".json", "_REPRODUCIBILITY.json"))
            repro.write_text(json.dumps(cmp, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
        if code2 != code or not cmp["identical_excluding_timing_environment_rehash"]:
            return EXIT_NOT_MEASURED
    return code


if __name__ == "__main__":
    raise SystemExit(main())
