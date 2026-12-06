"""LexMachina Evaluation — FAST-MVP REACH-PROTECTED SPLICE benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_REACH_PROTECTED_SPLICE_47624947201_HYPOTHESIS_V1.json``
and this instrument are committed BEFORE the first claim-bearing execution; the
freeze record pins both digests. Nothing here edits the frozen retrieval spec,
the accepted test file, any bar, rubric or verdict contract.

Question (the boundary the accepted quota family left open)
----------------------------------------------------------
The accepted FAST-MVP remedy cycle 47323519861 measured the whole frozen
counter-quota family {CPM, LF} x q in {5,10,15,20} at the shipped list budget
k=20 and returned REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE: q=15 recovers
every frozen counter authority on every question but trades exactly one
baseline counter id, and no point recovers AND preserves. The quota family cuts
the two reranked heads in BLOCKS (base[:k-q], then counter[:q]), so a base row
just past the block boundary is discarded even when the counter head does not
need the slot.

This benchmark tests the smallest label-free alternative: a SPLICE that orders
the two heads jointly by each row's BEST rank across the two heads (MIN) or by
strict round-robin alternation (ALT), over base M (current composition) and
base B (baseline channel), scored on the SAME frozen 24-cell population, the
SAME frozen ground truth, the SAME fixed budget k=20 and the SAME reach metric
as 47323519861 — so the new frontier is directly comparable, and the prior
frontier is re-derived inside this run as a sha-pinned non-re-derivation control
(C13).

Verdict vocabulary (frozen in the hypothesis, never invented after seeing data):
  NOT_MEASURED_VACUOUS                      (exit 2)
  NOT_MEASURED_ENVIRONMENT_ERROR            (exit 2)
  NOT_MEASURED_FAMILY_DEGENERATE            (exit 2)
  REACH_PROTECTED_SPLICE_RECOVERS_AT_BUDGET (exit 0)
  REACH_PROTECTED_SPLICE_RECOVERS_COUNTER_BUT_TRADES_BASELINE (exit 1)
  REACH_PROTECTED_SPLICE_INSUFFICIENT_AT_BUDGET (exit 1)

Reuse: replay/metric/shipped-reranker/merged-pool/prior-remedy helpers are
imported from the accepted FAST-MVP modules; the frozen spec, cache, accepted
multilingual and provenance suite are not modified. No universal-174k benchmark
is run.

Exit codes: 0 splice recovers at budget | 1 splice falsified |
            2 not measured / vacuous / degenerate (never a pass).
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
from evaluation.fast_mvp_counter_preserving_remedy_benchmark import (  # noqa: E402
    remedy_ids,
)

SCHEMA = "lex-evaluation-fast-mvp-reach-protected-splice-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_REACH_PROTECTED_SPLICE_47624947201_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "21c2a6084eeb27fc7d8cbf8492c77672864023ee890e957ba1eea92b7219a93c")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_REACH_PROTECTED_SPLICE_47624947201_FREEZE_V1_1.json")
FREEZE_V1_RELPATH = (
    "evaluation/FAST_MVP_REACH_PROTECTED_SPLICE_47624947201_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
PRIOR_COMPOSITION_RELPATH = (
    "results/evaluation/fast_mvp_merged_bundle_composition_benchmark/"
    "47292473016.json")
PRIOR_COMPOSITION_SHA256 = (
    "fc6677023084d12c46fccfe81f08cd98e57917ac9c5dde24bb01c3dc781dc093")
PRIOR_REMEDY_RELPATH = (
    "results/evaluation/fast_mvp_counter_preserving_remedy_benchmark/"
    "47323519861.json")
PRIOR_REMEDY_SHA256 = (
    "9457ddc388f7e81fbb61dd4ec84eefbffe3aaefcddfdb1bdd6d18eade308834f")
ANCHOR_CELL = "counter:petty-theft-dismissal:fr"
ANCHOR_ID = "ge_gerichte_CAPH_107_2004"

K_PRIMARY = 20
K_SECONDARY = 10
# (mode, base-label) pairs, in the frozen headline order.
SPLICE_FAMILIES: tuple[tuple[str, str], ...] = (
    ("MIN", "M"), ("ALT", "M"), ("MIN", "B"), ("ALT", "B"))
SPLICE_LABELS = tuple(f"{m}_{b}" for m, b in SPLICE_FAMILIES)
PRIOR_FAMILIES = ("CPM", "LF")
PRIOR_QUOTAS = (5, 10, 15, 20)

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

REPORTED_ONLY_GATES = frozenset({"C8_duplicates_reported_only"})

INF_RANK = 10 ** 9

CLAIM_CEILING = (
    "Read-only measurements on the frozen 4-question/24-cell cached OpenCaseLaw "
    "population at k=20. It measures whether a FROZEN OFFLINE PROXY of four "
    "label-free splice constructions of the two reranked channel heads recovers "
    "frozen known counter authority while preserving frozen baseline counter and "
    "relevant authority, at the SAME list budget as the current composition. It "
    "does NOT measure the live product's composition, the actual implementation "
    "of any splice, absolute retrieval quality, absolute recall, answer "
    "correctness, label soundness, jurist utility, cluster/visual utility, "
    "serving readiness, or any live network property (network_calls=0). It edits "
    "no frozen bar/rubric/threshold/predicate/verdict contract and issues no "
    "serve verdict."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pure construction helpers (unit-testable without the product)
# --------------------------------------------------------------------------- #

def _rank_map(ids: list[str]) -> dict[str, int]:
    """First-occurrence 0-based rank of every non-empty id in an ordered list."""
    out: dict[str, int] = {}
    for i, did in enumerate(ids):
        key = str(did or "")
        if key and key not in out:
            out[key] = i
    return out


def _ordered_union(base_ids: list[str], counter_ids: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for did in list(base_ids) + list(counter_ids):
        key = str(did or "")
        if key and key not in seen:
            out.append(key)
            seen.add(key)
    return out


def splice_ids(base_ids: list[str], counter_ids: list[str], mode: str,
               k: int = K_PRIMARY) -> list[str]:
    """Frozen label-free splice of two reranked heads.

    mode == "MIN": every candidate is keyed by
        (min(rank_base, rank_counter), rank_base, rank_counter) with a missing
        rank as +INF, ties broken by first occurrence in the candidate order;
        return the first k unique non-empty ids.
    mode == "ALT": strict round-robin, base[0], counter[0], base[1], counter[1],
        ... skipping ids already taken, until k unique non-empty ids.

    Reads only the two ordered id lists. Never reads any ground-truth set.
    """
    if mode == "MIN":
        rb = _rank_map(base_ids)
        rc = _rank_map(counter_ids)
        candidates = _ordered_union(base_ids, counter_ids)
        keyed = sorted(
            enumerate(candidates),
            key=lambda pair: (
                min(rb.get(pair[1], INF_RANK), rc.get(pair[1], INF_RANK)),
                rb.get(pair[1], INF_RANK),
                rc.get(pair[1], INF_RANK),
                pair[0]))
        out: list[str] = []
        seen: set[str] = set()
        for _idx, did in keyed:
            if did not in seen:
                out.append(did)
                seen.add(did)
            if len(out) >= k:
                break
        return out
    if mode == "ALT":
        out = []
        seen = set()
        for i in range(max(len(base_ids), len(counter_ids))):
            for lst in (base_ids, counter_ids):
                if i >= len(lst):
                    continue
                did = str(lst[i] or "")
                if did and did not in seen:
                    out.append(did)
                    seen.add(did)
                    if len(out) >= k:
                        return out
        return out
    raise ValueError(f"unknown splice mode {mode!r}")


def min_depth_curve(base_ids: list[str], counter_ids: list[str],
                    k: int = K_PRIMARY) -> list[int]:
    """REPORTED-ONLY: for t = 1..k, how many distinct ids have best rank <= t.

    Diagnoses head overlap: curve[-1] is |base[:k] u counter[:k]|. It never
    enters a verdict.
    """
    rb = _rank_map(base_ids)
    rc = _rank_map(counter_ids)
    best = [
        min(rb.get(d, INF_RANK), rc.get(d, INF_RANK))
        for d in _ordered_union(base_ids, counter_ids)
    ]
    return [sum(1 for b in best if b <= t) for t in range(1, k + 1)]


def reached_from_ids(gt_ids: list[str], ids: list[str],
                     k: int = K_PRIMARY) -> set[str]:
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


def evaluate_frontier(question_records: list[dict],
                       points: list[tuple[str, dict]],
                       lookup_key: str) -> list[dict]:
    """Score one family of constructions with the frozen recover/noharm rule.

    ``points`` is a list of (per-question reach key, meta) where meta is merged
    into the published frontier row (e.g. {"family": "CPM", "quota": 5}); the
    second element of the point names the dict inside each question record that
    holds the reach sets.
    """
    qmap = {q["slug"]: q for q in question_records}
    frontier: list[dict] = []
    for label, meta in points:
        per_question: dict[str, Any] = {}
        all_recover = True
        all_noharm = True
        for slug in frozen.SLUG_ORDER:
            rec = qmap[slug]
            c_ctr = set(rec["reach_union"]["C_counter"])
            b_ctr = set(rec["reach_union"]["B_counter"])
            b_rel = set(rec["reach_union"]["B_relevant"])
            r = rec[lookup_key][label]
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
        row = dict(meta)
        row.update({
            "all_recover": all_recover,
            "all_noharm": all_noharm,
            "success": all_recover and all_noharm,
            "per_question": per_question,
        })
        frontier.append(row)
    return frontier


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


def _frontier_key(row: dict) -> Any:
    """Canonical comparable form of a prior (family, quota) frontier row."""
    return {
        "family": row.get("family"),
        "quota": row.get("quota"),
        "all_recover": row.get("all_recover"),
        "all_noharm": row.get("all_noharm"),
        "success": row.get("success"),
        "per_question": row.get("per_question"),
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
    prior_comp_path = repo / PRIOR_COMPOSITION_RELPATH
    prior_remedy_path = repo / PRIOR_REMEDY_RELPATH

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": (
            "python -m evaluation.fast_mvp_reach_protected_splice_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "freeze_v1_record": FREEZE_V1_RELPATH,
        "authoring_defect_disclosure": (
            "The FREEZE_V1 instrument (sha256 3f02b0918586ed96e2ef7ec7c2806b"
            "96373418afa59e5593d9a8867388319e43) crashed at its FIRST execution "
            "with KeyError: 'quota' in the claim/report block AFTER the frontiers "
            "were computed in memory and BEFORE any artifact was written or any "
            "value printed: no measurement of this benchmark had been observed. "
            "FREEZE_V1_1 pins the repaired instrument; the repair is metadata "
            "only (frontier rows now carry {family, quota} from the point "
            "descriptor). No reach set, no recover/noharm predicate, no control, "
            "no verdict rule, no population and no threshold changed. The crash "
            "log is preserved at reports/evaluation/ and the failed attempt is "
            "recorded in the cycle report."),
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "splice_families": list(SPLICE_LABELS),
        "prior_frontier_families": list(PRIOR_FAMILIES),
        "prior_frontier_quotas": list(PRIOR_QUOTAS),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "merged_pool_is_offline_proxy": True,
        "splice_is_offline_proxy": True,
        "label_free_construction": True,
        "no_new_thresholds": True,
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
        "controls": [], "cells": [], "questions": [], "anchor": {},
        "splice_frontier": [], "prior_frontier_reproduced": [],
        "reported_only": {},
        "rehash_before_execution": {}, "rehash_after_execution": {},
    }

    # ---- freeze/pin check --------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
    except OSError as exc:
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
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
        record["verdict"] = "NOT_MEASURED_ENVIRONMENT_ERROR"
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

    prior_comp = prior_comp_sha = None
    prior_remedy = prior_remedy_sha = None
    try:
        prior_comp_sha = sha256_file(prior_comp_path)
        prior_comp = json.loads(prior_comp_path.read_text(encoding="utf-8"))
    except Exception:
        prior_comp = None
    try:
        prior_remedy_sha = sha256_file(prior_remedy_path)
        prior_remedy = json.loads(prior_remedy_path.read_text(encoding="utf-8"))
    except Exception:
        prior_remedy = None

    # ---- per-cell / per-question measurement --------------------------- #
    reranker_deterministic = True
    any_present = False
    cell_records: list[dict] = []
    question_records: list[dict] = []
    anchor_records: list[dict] = []
    c12_bad: list[str] = []
    c14_bad: list[str] = []

    for slug in frozen.SLUG_ORDER:
        question = questions[slug]
        counter_ids = [str(c["id"]) for c in question.get("known_counter_ids") or []]
        relevant_ids = [str(x) for x in (question.get("authority_ids") or [])]
        per_lang: dict[str, Any] = {}

        acc: dict[str, list[set[str]]] = {
            "B_counter": [], "B_relevant": [],
            "C_counter": [], "C_relevant": [],
            "M_counter": [], "M_relevant": [],
        }
        splice_acc: dict[str, dict[str, list[set[str]]]] = {
            label: {"counter": [], "relevant": []} for label in SPLICE_LABELS}
        prior_acc: dict[tuple[str, int], dict[str, list[set[str]]]] = {
            (fam, q): {"counter": [], "relevant": []}
            for fam in PRIOR_FAMILIES for q in PRIOR_QUOTAS}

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
            acc["B_counter"].append(b_counter)
            acc["B_relevant"].append(b_relevant)
            acc["C_counter"].append(c_counter)
            acc["C_relevant"].append(c_relevant)
            acc["M_counter"].append(m_counter)
            acc["M_relevant"].append(m_relevant)
            any_present = any_present or bool(
                b_counter or b_relevant or c_counter or c_relevant
                or m_counter or m_relevant)

            _mr, m_present = reach_and_present(
                counter_ids, mcell["rows"], list(range(len(mcell["rows"]))),
                len(mcell["rows"]) + 1)
            any_present = any_present or bool(m_present)

            merged_ids = [str(r.get("decision_id") or "") for r in mcell["rows"]]
            merged_id_set = set(merged_ids)

            lang_splices: dict[str, Any] = {}
            lang_prior: dict[str, Any] = {}
            for (mode, base) in SPLICE_FAMILIES:
                label = f"{mode}_{base}"
                base_ids = m_ids if base == "M" else b_ids
                s_ids = splice_ids(base_ids, c_ids, mode, K_PRIMARY)
                if (len(s_ids) > K_PRIMARY
                        or len(set(s_ids)) != len(s_ids)
                        or any(not x for x in s_ids)
                        or any(x not in merged_id_set for x in s_ids)):
                    c12_bad.append(f"{label}:{slug}:{lang}")
                s_order = ids_to_pool_order(s_ids, mcell["rows"])
                s_counter, _ = reach_and_present(
                    counter_ids, mcell["rows"], s_order, K_PRIMARY)
                s_relevant, _ = reach_and_present(
                    relevant_ids, mcell["rows"], s_order, K_PRIMARY)
                splice_acc[label]["counter"].append(s_counter)
                splice_acc[label]["relevant"].append(s_relevant)
                lang_splices[label] = {
                    "n_ids": len(s_ids),
                    "ids": s_ids,
                    "counter_reached_k20": sorted(s_counter),
                    "relevant_reached_k20": sorted(s_relevant),
                    "min_depth_curve_reported_only": min_depth_curve(
                        base_ids, c_ids, K_PRIMARY),
                }

            # C14: the splice list must not coincide with a prior CPM/LF list
            prior_lists = {
                f"{fam}_q{q}": remedy_ids(
                    m_ids if fam == "CPM" else b_ids, c_ids, q, K_PRIMARY)
                for fam in PRIOR_FAMILIES for q in PRIOR_QUOTAS}
            for label, entry in lang_splices.items():
                if not any(entry["ids"] != other
                            for other in prior_lists.values()):
                    c14_bad.append(f"{label}:{slug}:{lang}")

            # prior frontier re-derived as a sha-pinned control (C13)
            for fam in PRIOR_FAMILIES:
                base_ids = m_ids if fam == "CPM" else b_ids
                for q in PRIOR_QUOTAS:
                    p_ids = remedy_ids(base_ids, c_ids, q, K_PRIMARY)
                    p_order = ids_to_pool_order(p_ids, mcell["rows"])
                    p_counter, _ = reach_and_present(
                        counter_ids, mcell["rows"], p_order, K_PRIMARY)
                    p_relevant, _ = reach_and_present(
                        relevant_ids, mcell["rows"], p_order, K_PRIMARY)
                    prior_acc[(fam, q)]["counter"].append(p_counter)
                    prior_acc[(fam, q)]["relevant"].append(p_relevant)
                    lang_prior[f"{fam}_q{q}"] = {
                        "n_ids": len(p_ids),
                        "counter_reached_k20": sorted(p_counter),
                        "relevant_reached_k20": sorted(p_relevant),
                    }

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
                        "product_rank": _rank_in_ids(ANCHOR_ID, reranked_ids),
                    })

            per_lang[lang] = {
                "merged_meta": merge_meta,
                "B_counter_reached_k20": sorted(b_counter),
                "B_relevant_reached_k20": sorted(b_relevant),
                "C_counter_reached_k20": sorted(c_counter),
                "M_counter_reached_k20": sorted(m_counter),
                "M_relevant_reached_k20": sorted(m_relevant),
                "splices": lang_splices,
                "prior_frontier_recomputed": lang_prior,
                "head_union_reported_only": {
                    "size_M20_union_C20": len(
                        set(m_ids[:K_PRIMARY]) | set(c_ids[:K_PRIMARY])),
                    "size_B20_union_C20": len(
                        set(b_ids[:K_PRIMARY]) | set(c_ids[:K_PRIMARY])),
                    "n_pool_rows": len(mcell["rows"]),
                },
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
        q_splices: dict[str, Any] = {}
        for label, sets in splice_acc.items():
            q_splices[label] = {
                "counter_reach": sorted(union_of(sets["counter"])),
                "relevant_reach": sorted(union_of(sets["relevant"])),
            }
        q_prior: dict[str, Any] = {}
        for (fam, q), sets in prior_acc.items():
            q_prior[f"{fam}_q{q}"] = {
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
            "splices": q_splices,
            "prior_frontier_recomputed": q_prior,
            "per_language": per_lang,
        })

    # ---- frontiers ------------------------------------------------------ #
    qmap = {q["slug"]: q for q in question_records}
    splice_points = [(label, {"family": label}) for label in SPLICE_LABELS]
    splice_frontier = evaluate_frontier(
        question_records, splice_points, "splices")
    prior_points = [(f"{fam}_q{q}", {"family": fam, "quota": q})
                    for fam in PRIOR_FAMILIES for q in PRIOR_QUOTAS]
    prior_recomputed = evaluate_frontier(
        question_records, prior_points, "prior_frontier_recomputed")

    record["cells"] = cell_records
    record["questions"] = question_records
    record["splice_frontier"] = splice_frontier
    record["prior_frontier_reproduced"] = prior_recomputed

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

    # C11 reproduction of the committed merged-composition record
    c11_bad: list[str] = []
    comp_match = {
        "prior_result_present": prior_comp is not None,
        "prior_result_sha256": prior_comp_sha,
        "prior_result_sha_matches_pin": prior_comp_sha == PRIOR_COMPOSITION_SHA256,
    }
    if prior_comp is None or prior_comp_sha != PRIOR_COMPOSITION_SHA256:
        c11_bad.append("prior_result_missing_or_sha_drift")
    else:
        prior_q = {q["slug"]: q for q in prior_comp.get("questions", [])}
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
        prior=comp_match, offenders=c11_bad))

    # C12 splice construction validity
    record["controls"].append(_gate(
        "C12_splice_construction_validity", not c12_bad,
        "" if not c12_bad else f"splice construction invalid for {c12_bad}",
        offenders=c12_bad,
        rule="<=k unique non-empty ids drawn only from the merged pool"))

    # C13 prior frontier reproduction (non-re-derivation anchor)
    c13_bad: list[str] = []
    remedy_match = {
        "prior_remedy_present": prior_remedy is not None,
        "prior_remedy_sha256": prior_remedy_sha,
        "prior_remedy_sha_matches_pin": prior_remedy_sha == PRIOR_REMEDY_SHA256,
    }
    if prior_remedy is None or prior_remedy_sha != PRIOR_REMEDY_SHA256:
        c13_bad.append("prior_remedy_record_missing_or_sha_drift")
    else:
        committed = [_frontier_key(r) for r in
                     prior_remedy.get("remedy_frontier", [])]
        recomputed = [_frontier_key(r) for r in prior_recomputed]
        if committed != recomputed:
            for a, b in zip(committed, recomputed):
                if a != b:
                    c13_bad.append(f"differing_point:{a.get('family')}:"
                                   f"{a.get('quota')}")
            if len(committed) != len(recomputed):
                c13_bad.append(
                    f"point_count:{len(committed)}!={len(recomputed)}")
    record["controls"].append(_gate(
        "C13_prior_frontier_reproduction", not c13_bad,
        "" if not c13_bad else
        f"recomputed CPM/LF frontier differs from committed 47323519861 for "
        f"{c13_bad}",
        prior=remedy_match, offenders=c13_bad))

    # C14 splice family distinctness from every prior construction
    record["controls"].append(_gate(
        "C14_splice_family_distinctness", not c14_bad,
        "" if not c14_bad else
        f"every splice list coincided with a prior CPM/LF list on {c14_bad}",
        offenders=c14_bad,
        rule=">=1 splice id list differs from every CPM/LF id list on >=1 cell"))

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

    # ---- reported-only diagnostics ------------------------------------- #
    def _loss_count(row: dict) -> int:
        return sum(
            len(row["per_question"][slug]["counter_missing_vs_B"])
            + len(row["per_question"][slug]["relevant_missing_vs_B"])
            for slug in frozen.SLUG_ORDER)

    prior_recover_all = [r for r in prior_recomputed if r["all_recover"]]
    best_prior = min(prior_recover_all, key=_loss_count) \
        if prior_recover_all else None
    best_prior_losses = _loss_count(best_prior) if best_prior else None
    dominance_rows = [
        {"family": r["family"], "losses_vs_B": _loss_count(r),
         "all_recover": r["all_recover"],
         "recovers_and_loses_strictly_less_than_best_prior":
             bool(r["all_recover"] and best_prior_losses is not None
                  and _loss_count(r) < best_prior_losses)}
        for r in splice_frontier]
    record["reported_only"] = {
        "head_union_size_at_k": [
            {"slug": slug, "language": lang,
             **per["head_union_reported_only"]}
            for slug in frozen.SLUG_ORDER
            for lang, per in qmap[slug]["per_language"].items()],
        "min_depth_curve_per_cell": [
            {"slug": slug, "language": lang, "mode_base": label,
             "curve": entry["min_depth_curve_reported_only"]}
            for slug in frozen.SLUG_ORDER
            for lang, pc in qmap[slug]["per_language"].items()
            for label, entry in pc["splices"].items()],
        "dominance_vs_best_prior_quota_point": {
            "best_prior_family": (best_prior["family"]
                                  if best_prior else None),
            "best_prior_losses_vs_B": best_prior_losses,
            "splice_points": dominance_rows,
        },
        "h_dominance_holds": any(
            d["recovers_and_loses_strictly_less_than_best_prior"]
            for d in dominance_rows),
        "note": "reported-only: none of these fields enters a verdict",
    }

    # ---- claim / verdict ----------------------------------------------- #
    splice_success = [r for r in splice_frontier if r["success"]]
    splice_recover_all = [r for r in splice_frontier if r["all_recover"]]
    any_splice_point = len(splice_frontier) == len(SPLICE_LABELS)
    family_degenerate = bool(c14_bad)

    blocking_controls = (
        c1["passed"] and c2["passed"] and c3["passed"] and c4["passed"]
        and c5_ok and c6_ok and not c9_bad and pins_ok and anchor_present
        and not c11_bad and not c12_bad and not c13_bad)
    if not blocking_controls:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = [
            c["gate"] for c in record["controls"]
            if c["gate"].startswith("C") and c["passed"] is False
            and c["gate"] not in REPORTED_ONLY_GATES]
    elif family_degenerate:
        record["verdict"] = "NOT_MEASURED_FAMILY_DEGENERATE"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = ["C14_splice_family_distinctness"]
    elif not any_present or not any_splice_point:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = []
    elif splice_success:
        best = splice_success[0]
        record["verdict"] = "REACH_PROTECTED_SPLICE_RECOVERS_AT_BUDGET"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []
        record["smallest_successful_family"] = best["family"]
    elif splice_recover_all:
        record["verdict"] = (
            "REACH_PROTECTED_SPLICE_RECOVERS_COUNTER_BUT_TRADES_BASELINE")
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
        record["smallest_successful_family"] = None
    else:
        record["verdict"] = "REACH_PROTECTED_SPLICE_INSUFFICIENT_AT_BUDGET"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
        record["smallest_successful_family"] = None

    record["claim"] = {
        "rule": "vacuous -> family degenerate -> splice success (headline order "
                "MIN_M, ALT_M, MIN_B, ALT_B) -> recover-but-trades-baseline -> "
                "splice-insufficient",
        "n_questions": len(question_records),
        "known_counter_ids_total": known_total,
        "authority_ids_total": relevant_total,
        "any_frozen_id_present": any_present,
        "headline_family_order": list(SPLICE_LABELS),
        "frontier": [
            {"family": r["family"], "all_recover": r["all_recover"],
             "all_noharm": r["all_noharm"], "success": r["success"],
             "losses_vs_B": _loss_count(r)}
            for r in splice_frontier],
        "prior_frontier_reproduced": [
            {"family": r["family"], "quota": r["quota"],
             "all_recover": r["all_recover"], "all_noharm": r["all_noharm"],
             "success": r["success"], "losses_vs_B": _loss_count(r)}
            for r in prior_recomputed],
        "verdict": record.get("verdict"),
        "smallest_successful_family": record.get("smallest_successful_family"),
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
