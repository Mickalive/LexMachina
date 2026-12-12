#!/usr/bin/env python3
"""LexMachina Evaluation - FAST-MVP MULTILINGUAL MERGE-BURIAL benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879_HYPOTHESIS_V1.json``
and this instrument are committed BEFORE the first claim-bearing execution; the
freeze record pins both digests. Nothing here edits the frozen retrieval spec,
the accepted test file, any bar, rubric, threshold, predicate or verdict
contract.

WHY THIS FILE EXISTS (v68 PIVOT_WITHIN_MISSION, accepted cycle 48875118218)
--------------------------------------------------------------------------
The last accepted evaluation cycle recorded NOT_YET_DISCRIMINATING for v68
ordered item (2) and recommended moving the FR/DE/IT counter-authority coverage
claim to the frozen 24-cell retrieval cache, which does carry Italian queries
and frozen counter ids. This instrument executes that pivot: it measures the
SHIPPED product composition on that cache instead of waiting on the frozen
15-member bundle family.

The prior FAST-MVP cuts did not answer this question:
  * 39587184968  counter channel per language, INPUT order, no shipped reranker,
                 no merged pool -> REACH_LOST for 3/4 questions;
  * 47238138383  counter-plan reach as a UNION over fr/de/it, input order;
  * 47292473016  merged-pool burial as a UNION over fr/de/it (publishes
                 per-language cells, but has no per-language verdict).

What is NEW here is the per-language COMPOSITION REGRESSION cut: for each
(question, language) pair, does the shipped merged+user-query composition drop
known counter authority that the dedicated counter pass (counter rows with the
counter query, same shipped reranker) reached in that SAME language?

WHAT IS MEASURED (all offline, from the frozen cache)
-----------------------------------------------------
* ``dedicated_reach`` - known_counter ids at rank < 20 when the counter cell is
  reranked with the counter query by ``rerank_product_bundle``;
* ``merged_reach``    - known_counter ids at rank < 20 when the merged pool
  (baseline rows in return order, then counter-only rows by exact decision_id)
  is reranked with the BASELINE (user) query by the same shipped reranker;
* ``merge_buried``    - dedicated_reach - merged_reach;
* ``merge_burial``    - dedicated_reach non-empty AND merged_reach empty.

FROZEN RULE (hypothesis file, committed before execution)
---------------------------------------------------------
  NOT_MEASURED_VACUOUS (exit 2)
      pins/controls fail, or no measurable (question, language) pair;
  MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY (exit 1)
      some measurable pair has dedication non-empty and merged empty;
  MERGED_BUNDLE_PRESERVES_PER_LANGUAGE_COUNTER_AUTHORITY (exit 0)
      no measurable pair has merge burial.

NOT_MEASURED is never a pass. A pair whose dedicated pass already reached zero
is NOT a merge-burial falsification; it is published read-only.

SCRATCH-RUN OBLIGATION
----------------------
``--out`` / ``--report`` MUST be given for any non-claim-bearing invocation (a
unit test, a local poke); the defaults are this run's committed claim-bearing
paths and a scratch run would overwrite them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    DEFAULT_MOUNTS,
    K_PRIMARY,
    K_SECONDARY,
    gt_for,
    hits_at,
    mount_head,
    numeric_environment,
    oracle_ordering,
    presence_index,
    replay_cells,
    resolve_product_root,
    sha256_file,
    utc_now,
)
from evaluation.fast_mvp_shipping_reranker_recall_benchmark import (  # noqa: E402
    rerank_order,
)
from evaluation.fast_mvp_merged_bundle_composition_benchmark import (  # noqa: E402
    merge_rows,
    merged_cell,
)

SCHEMA = "lex-evaluation-fast-mvp-multilingual-merge-burial-benchmark/1"
RUN_ID = "48929894879"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
ENGINE_RELPATH = "evaluation/fast_mvp_multilingual_merge_burial_benchmark.py"

DEFAULT_OUT = REPO_ROOT / "results" / "evaluation" / (
    "fast_mvp_multilingual_merge_burial_benchmark") / f"{RUN_ID}.json"
DEFAULT_REPORT = REPO_ROOT / "reports" / "evaluation" / (
    f"FAST_MVP_MULTILINGUAL_MERGE_BURIAL_{RUN_ID}.md")

EXIT_HELD = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

VERDICT_BURIES = "MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY"
VERDICT_HELD = "MERGED_BUNDLE_PRESERVES_PER_LANGUAGE_COUNTER_AUTHORITY"
VERDICT_VACUOUS = "NOT_MEASURED_VACUOUS"

CLAIM_CEILING = (
    "One narrow, relative, per-language composition claim on a frozen 24-cell "
    "offline cache: whether the shipped merged+user-query composition drops "
    "counter authority that the dedicated counter pass reached in the same "
    "language. It does NOT measure absolute retrieval quality, the live product "
    "pipeline, the product's counter-cell reranking, label soundness, the "
    "absolute LABEL_SOUND/GEOMETRY_SOUND bars, jurist utility, serving "
    "readiness, packet admission or any live network property "
    "(network_calls=0). It edits no frozen bar/rubric/threshold/predicate/"
    "verdict contract, issues no serve verdict and runs no universal-174k "
    "benchmark."
)
NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# pins / helpers
# --------------------------------------------------------------------------- #

def _cache_manifest(cache_dir: Path) -> tuple[str, int]:
    files = sorted(p for p in cache_dir.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p.relative_to(cache_dir)).encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest(), len(files)


def _gate(name: str, passed: bool | None, detail: str, **measured: Any) -> dict:
    return {"gate": name, "passed": passed, "detail": detail,
            "measured": measured}


def _load_product_rerank(mount: Path):
    if str(mount) not in sys.path:
        sys.path.insert(0, str(mount))
    from product.query.relevance import rerank_product_bundle  # noqa: PLC0415
    return rerank_product_bundle


def _reached_and_present(gt_ids: list[str], cell: dict, rerank, *,
                         query_mode: str) -> dict:
    order, ids, prov = rerank_order(rerank, cell)
    index = presence_index(cell["rows"])
    _hits, ranks = hits_at(gt_ids, index, order, K_PRIMARY)
    reached20 = sorted(g for g, r in ranks.items() if r is not None and r < K_PRIMARY)
    reached10 = sorted(g for g, r in ranks.items() if r is not None and r < K_SECONDARY)
    present = sorted(g for g in gt_ids if index.get(frozen.alnum_core(g)))
    return {
        "query_mode": query_mode,
        "n_rows": len(cell["rows"]),
        "product_order_len": len(order),
        "product_rerank_method": prov.get("method"),
        "product_rerank_remote_head_recall": prov.get("remote_head_recall"),
        "present": present,
        "reached_k20": reached20,
        "reached_k10_reported_only": reached10,
        "ranks_k20": {g: r for g, r in ranks.items()},
    }


def _measure_once(spec: dict, cells: list[dict], rerank) -> dict:
    questions = {q["slug"]: q for q in spec["questions"]}
    by = {(c["slug"], c["channel"], c["language"]): c for c in cells}
    pairs: list[dict] = []
    any_measurable = False
    any_present_gt = False
    for slug in frozen.SLUG_ORDER:
        q = questions[slug]
        gt = gt_for(q, "counter")
        for lang in frozen.LANGUAGES:
            bcell = by[(slug, "baseline", lang)]
            ccell = by[(slug, "counter", lang)]
            dedicated = _reached_and_present(
                gt, ccell, rerank, query_mode="counter")
            mcell, meta = merged_cell(
                bcell, ccell, query=q["queries"]["baseline"][lang])
            merged = _reached_and_present(
                gt, mcell, rerank, query_mode="user")
            present_any = bool(dedicated["present"] or merged["present"])
            measurable = bool(
                gt
                and ccell["status"] == 200 and ccell["n_rows"] > 0
                and bcell["status"] == 200 and bcell["n_rows"] > 0
                and present_any)
            buried = sorted(set(dedicated["reached_k20"]) -
                            set(merged["reached_k20"]))
            merge_burial = bool(dedicated["reached_k20"]) and not merged["reached_k20"]
            if measurable:
                any_measurable = True
            if present_any:
                any_present_gt = True
            ids = [str(r.get("decision_id") or "") for r in mcell["rows"]]
            construction_valid = bool(
                meta["n_merged"] == meta["n_baseline"] + meta["n_counter_only"]
                and len(ids) == len(set(ids)))
            pairs.append({
                "slug": slug,
                "language": lang,
                "n_known_counter": len(gt),
                "counter_cell_rows": ccell["n_rows"],
                "baseline_cell_rows": bcell["n_rows"],
                "executed_query_language": lang,
                "measurable": measurable,
                "dedicated_counter_pass": dedicated,
                "merged_user_composition": merged,
                "merge_buried_ids": buried,
                "merge_burial": merge_burial,
                "merged_construction": {**meta, "construction_valid": construction_valid},
                "k10_reported_only": {
                    "dedicated": dedicated["reached_k10_reported_only"],
                    "merged": merged["reached_k10_reported_only"],
                },
            })
    return {
        "pairs": pairs,
        "any_measurable": any_measurable,
        "any_present_gt": any_present_gt,
    }


def _verdict(m: dict, controls_ok: bool) -> tuple[str, int]:
    if not controls_ok or not m["any_measurable"] or not m["any_present_gt"]:
        return VERDICT_VACUOUS, EXIT_NOT_MEASURED
    if any(p["merge_burial"] for p in m["pairs"] if p["measurable"]):
        return VERDICT_BURIES, EXIT_FALSIFIED
    return VERDICT_HELD, EXIT_HELD


def _normalise(m: dict) -> list[dict]:
    out = []
    for p in m["pairs"]:
        out.append({
            "slug": p["slug"],
            "language": p["language"],
            "measurable": p["measurable"],
            "dedicated_k20": p["dedicated_counter_pass"]["reached_k20"],
            "merged_k20": p["merged_user_composition"]["reached_k20"],
            "merge_buried_ids": p["merge_buried_ids"],
            "merge_burial": p["merge_burial"],
            "construction_valid": p["merged_construction"]["construction_valid"],
        })
    return out


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #

def run(run_id: str, out: Path | None, report: Path | None,
        mount_arg: str | None, repo: Path) -> tuple[int, dict]:
    spec_path = repo / SPEC_RELPATH
    hyp_path = repo / HYPOTHESIS_RELPATH
    freeze_path = repo / FREEZE_RELPATH
    instr_path = repo / ENGINE_RELPATH
    cache_dir = repo / CACHE_RELDIR

    freeze = json.loads(freeze_path.read_text(encoding="utf-8")) if freeze_path.is_file() else {}
    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": (
            "python -m evaluation.fast_mvp_multilingual_merge_burial_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "cache_reldir": CACHE_RELDIR,
        "cache_manifest_sha256_pin": CACHE_MANIFEST_SHA256,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "merged_pool_is_offline_proxy": True,
        "no_new_thresholds": True,
        "no_universal_174k_benchmarks": True,
        "no_frozen_edits": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "claim_ceiling": CLAIM_CEILING,
        "no_174k_benchmark_rerun": NO_174K,
        "numeric_environment": numeric_environment(),
        "controls": [], "pairs": [], "aggregate": {}, "anchor": {},
        "pins_before_execution": {}, "pins_after_execution": {},
    }

    # ---- freeze pins --------------------------------------------------- #
    pins_before = {
        "spec_sha256": sha256_file(spec_path),
        "hypothesis_sha256": sha256_file(hyp_path),
        "instrument_sha256": sha256_file(instr_path),
    }
    record["pins_before_execution"] = pins_before
    freeze_hyp = ((freeze.get("hypothesis") or {}).get("sha256"))
    freeze_instr = freeze.get("instrument_sha256")
    pins_ok = bool(
        pins_before["spec_sha256"] == SPEC_SHA256
        and freeze
        and freeze_hyp == pins_before["hypothesis_sha256"]
        and freeze_instr == pins_before["instrument_sha256"])
    record["freeze_pin_check"] = {
        "freeze_record_present": bool(freeze),
        "spec_matches_pin": pins_before["spec_sha256"] == SPEC_SHA256,
        "hypothesis_matches_freeze_pin": freeze_hyp == pins_before["hypothesis_sha256"],
        "instrument_matches_freeze_pin": freeze_instr == pins_before["instrument_sha256"],
    }
    if not pins_ok:
        record["verdict"] = VERDICT_VACUOUS
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = "freeze/pin drift: see freeze_pin_check"
        return EXIT_NOT_MEASURED, record

    # ---- C1 frozen spec ------------------------------------------------ #
    try:
        spec = frozen.load_frozen()
        spec_ok = sha256_file(spec_path) == SPEC_SHA256
        c1 = _gate("C1_frozen_spec_digest", spec_ok,
                   "frozen.load_frozen() accepted the spec and the on-disk sha "
                   "matches the pre-execution pin", spec_sha256=SPEC_SHA256)
    except Exception as exc:  # noqa: BLE001
        spec = None
        c1 = _gate("C1_frozen_spec_digest", False, f"frozen spec rejected: {exc}")
    record["controls"].append(c1)
    if not c1["passed"]:
        record["verdict"] = VERDICT_VACUOUS
        record["exit_code"] = EXIT_NOT_MEASURED
        return EXIT_NOT_MEASURED, record

    # ---- mount + shipped reranker -------------------------------------- #
    mount = resolve_product_root(mount_arg)
    if mount is None:
        record["controls"].append(_gate(
            "C0_product_mount", False, "no product mount resolvable"))
        record["verdict"] = VERDICT_VACUOUS
        record["exit_code"] = EXIT_NOT_MEASURED
        return EXIT_NOT_MEASURED, record
    record["product_mount"] = str(mount)
    record["product_mount_head"] = mount_head(mount)
    try:
        rerank = _load_product_rerank(mount)
        rerank_ok = callable(rerank)
        rerank_error = None
    except Exception as exc:  # noqa: BLE001
        rerank = None
        rerank_ok = False
        rerank_error = f"{type(exc).__name__}: {exc}"
    record["controls"].append(_gate(
        "C0_shipped_reranker_import", rerank_ok,
        "product.query.relevance.rerank_product_bundle imported from the mount"
        if rerank_ok else f"reranker import failed: {rerank_error}",
        mount_head=record["product_mount_head"]))
    if not rerank_ok:
        record["verdict"] = VERDICT_VACUOUS
        record["exit_code"] = EXIT_NOT_MEASURED
        return EXIT_NOT_MEASURED, record

    t0 = time.time()
    # ---- replay + C2 cache integrity ----------------------------------- #
    cells, replay_meta = replay_cells(spec, cache_dir)
    manifest_sha, n_cache = _cache_manifest(cache_dir)
    bad_cache = []
    for c in cells:
        if not (c["status"] == 200 and c["from_cache"]
                and c["rows_aligned"]
                and c["cache_body_rehash"] == c["cache_body_sha256_field"]):
            bad_cache.append(c["query_key"])
    c2 = _gate(
        "C2_cache_integrity",
        bool(not bad_cache and len(cells) == 24
             and manifest_sha == CACHE_MANIFEST_SHA256),
        "all 24 cached cells replayed offline with status 200, from_cache, "
        "aligned rows, cache body re-hash == recorded body sha, manifest sha "
        "matches the pin" if not bad_cache else f"bad cache cells: {bad_cache}",
        n_cells=len(cells), n_cache_files=n_cache,
        manifest_sha256=manifest_sha, bad_cells=bad_cache,
        statuses=replay_meta.get("statuses"))
    record["controls"].append(c2)
    record["replay"] = replay_meta
    record["cache_manifest"] = {"sha256": manifest_sha, "n_files": n_cache}

    # ---- measurement (twice for determinism) --------------------------- #
    m1 = _measure_once(spec, cells, rerank)
    m2 = _measure_once(spec, cells, rerank)
    deterministic = _normalise(m1) == _normalise(m2)
    c4 = _gate("C4_determinism", deterministic,
               "the full per-pair measurement was executed twice and is identical")
    record["controls"].append(c4)

    # ---- C5 non-vacuity ------------------------------------------------ #
    c5 = _gate("C5_non_vacuity",
               bool(m1["any_measurable"] and m1["any_present_gt"]),
               "at least one measurable pair and at least one frozen known_counter "
               "id present somewhere",
               n_measurable=sum(1 for p in m1["pairs"] if p["measurable"]),
               any_present_gt=m1["any_present_gt"])
    record["controls"].append(c5)

    # ---- C6 metric liveness (independent of the product ordering) ------ #
    live_ok = True
    live_detail = []
    for p in m1["pairs"]:
        if not p["measurable"]:
            continue
        slug, lang = p["slug"], p["language"]
        q = next(qq for qq in spec["questions"] if qq["slug"] == slug)
        gt = gt_for(q, "counter")
        bcell = next(c for c in cells if c["slug"] == slug
                     and c["channel"] == "baseline" and c["language"] == lang)
        ccell = next(c for c in cells if c["slug"] == slug
                     and c["channel"] == "counter" and c["language"] == lang)
        mcell, _ = merged_cell(bcell, ccell, query=q["queries"]["baseline"][lang])
        idx = presence_index(mcell["rows"])
        present = [g for g in gt if idx.get(frozen.alnum_core(g))]
        empty_hits, _ = hits_at(gt, idx, [], K_PRIMARY)
        oracle = oracle_ordering(mcell["rows"], gt)
        oracle_hits, _ = hits_at(gt, idx, oracle, K_PRIMARY)
        ok = empty_hits == 0 and oracle_hits == len(present)
        live_ok = live_ok and ok
        if not ok:
            live_detail.append({"slug": slug, "language": lang,
                                "empty_hits": empty_hits,
                                "oracle_hits": oracle_hits,
                                "present": len(present)})
    c6 = _gate("C6_metric_liveness", live_ok,
               "empty ordering reaches zero; an oracle ordering reaches every "
               "present frozen known_counter id" if live_ok
               else f"metric liveness failed: {live_detail}",
               failures=live_detail)
    record["controls"].append(c6)

    # ---- C7 source validity (accepted helper) -------------------------- #
    src_ok = True
    src_detail: dict[str, dict] = {}
    for q in spec["questions"]:
        res = gates.source_rows_valid(q, cells)
        src_detail[q["slug"]] = {
            "passed": res.get("passed"),
            "n_rows": (res.get("measured") or {}).get("n_rows"),
            "n_offenders": (res.get("measured") or {}).get("n_offenders"),
        }
        src_ok = src_ok and bool(res.get("passed"))
    record["controls"].append(_gate(
        "C7_source_validity", src_ok,
        "accepted gates.source_rows_valid passes for every question's pooled rows"
        if src_ok else "source validity failed for at least one question",
        per_question=src_detail))

    # ---- C8 merged-pool construction ----------------------------------- #
    bad_construction = [f"{p['slug']}:{p['language']}"
                        for p in m1["pairs"]
                        if not p["merged_construction"]["construction_valid"]]
    record["controls"].append(_gate(
        "C8_merged_construction", not bad_construction,
        "merged pool = baseline rows + counter-only rows, deduped by exact "
        "decision_id" if not bad_construction
        else f"invalid merged construction: {bad_construction}",
        bad=bad_construction))

    # ---- C9 offline ---------------------------------------------------- #
    offline_ok = all(c["from_cache"] for c in cells)
    record["controls"].append(_gate(
        "C9_offline_cache_served", offline_ok,
        "every one of the 24 cells was served from the cache (network_calls=0)",
        n_from_cache=sum(1 for c in cells if c["from_cache"])))

    controls_ok = all(c["passed"] for c in record["controls"])
    # ---- C3 pins before/after ------------------------------------------ #
    pins_after = {
        "spec_sha256": sha256_file(spec_path),
        "hypothesis_sha256": sha256_file(hyp_path),
        "instrument_sha256": sha256_file(instr_path),
        "product_mount_head": mount_head(mount),
    }
    record["pins_after_execution"] = pins_after
    c3_ok = bool(
        pins_after["spec_sha256"] == pins_before["spec_sha256"]
        and pins_after["hypothesis_sha256"] == pins_before["hypothesis_sha256"]
        and pins_after["instrument_sha256"] == pins_before["instrument_sha256"]
        and pins_after["product_mount_head"] == record["product_mount_head"])
    record["controls"].append(_gate(
        "C3_pins_before_after", c3_ok,
        "spec/hypothesis/instrument/product mount head unchanged before and after",
        before=pins_before, after=pins_after))
    controls_ok = all(c["passed"] for c in record["controls"])

    # ---- verdict + aggregate ------------------------------------------- #
    verdict, exit_code = _verdict(m1, controls_ok)
    record["verdict"] = verdict
    record["exit_code"] = exit_code
    record["failed_controls"] = [c["gate"] for c in record["controls"]
                                 if not c["passed"]]
    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(1 for c in record["controls"] if c["passed"])
    record["pairs"] = m1["pairs"]

    per_question: dict[str, dict] = {}
    for slug in frozen.SLUG_ORDER:
        qpairs = [p for p in m1["pairs"] if p["slug"] == slug]
        per_question[slug] = {
            "n_known_counter": len(gt_for(
                next(q for q in spec["questions"] if q["slug"] == slug), "counter")),
            "per_language": {
                p["language"]: {
                    "measurable": p["measurable"],
                    "dedicated_reach_k20": p["dedicated_counter_pass"]["reached_k20"],
                    "merged_reach_k20": p["merged_user_composition"]["reached_k20"],
                    "merge_buried_ids": p["merge_buried_ids"],
                    "merge_burial": p["merge_burial"],
                } for p in qpairs
            },
            "dedicated_union_over_languages": sorted({
                g for p in qpairs
                for g in p["dedicated_counter_pass"]["reached_k20"]}),
            "merged_union_over_languages": sorted({
                g for p in qpairs
                for g in p["merged_user_composition"]["reached_k20"]}),
        }
    record["aggregate"] = {
        "per_question": per_question,
        "n_pairs": len(m1["pairs"]),
        "n_measurable_pairs": sum(1 for p in m1["pairs"] if p["measurable"]),
        "n_merge_burial_pairs": sum(
            1 for p in m1["pairs"] if p["merge_burial"]),
        "merge_burial_pairs": [
            f"{p['slug']}:{p['language']}" for p in m1["pairs"]
            if p["merge_burial"]],
        "distinct_languages_with_any_reach": sorted({
            p["language"] for p in m1["pairs"]
            if p["dedicated_counter_pass"]["reached_k20"]
            or p["merged_user_composition"]["reached_k20"]}),
        "note": (
            "absolute per-language reach is REPUBLISHED read-only; the frozen "
            "verdict scores ONLY the merge-burial composition regression, never "
            "the search layer's absolute reach"),
    }
    record["determinism"] = {"identical_excluding_timing": deterministic}
    record["elapsed_seconds"] = round(time.time() - t0, 3)

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    if report is not None:
        write_report(record, report)
    return exit_code, record


def write_report(rec: dict, path: Path) -> None:
    agg = rec["aggregate"]
    lines = [
        f"# FAST-MVP multilingual merge-burial benchmark - run {rec['run_id']}",
        "",
        f"- Lane: **evaluation** | direction: **v68** | verdict: "
        f"**{rec['verdict']}** (exit {rec['exit_code']})",
        f"- Product mount: `{rec.get('product_mount')}` head "
        f"`{rec.get('product_mount_head')}`",
        f"- Frozen spec: `{SPEC_RELPATH}` (`{SPEC_SHA256}`)",
        f"- Cache manifest: `{rec['cache_manifest']['sha256']}` "
        f"({rec['cache_manifest']['n_files']} files)",
        f"- Argument: `python -m "
        f"evaluation.fast_mvp_multilingual_merge_burial_benchmark "
        f"--run-id {rec['run_id']}`",
        "",
        "## Question",
        "",
        "On the frozen 4-question x 2-channel x 3-language cached OpenCaseLaw "
        "population, at k=20, with the SHIPPED reranker "
        "(`product.query.relevance.rerank_product_bundle`), does merging "
        "counter-intent rows into the baseline pool and reranking with the "
        "user's natural-language question NEWLY lose, in a specific language, "
        "known counter authority that the dedicated counter pass reached in "
        "that same language?",
        "",
        "## Per-language result",
        "",
        "| question | lang | measurable | dedicated reach@20 | merged reach@20 | merge-buried ids | burial |",
        "|---|---|:--:|---|---|---|---|",
    ]
    for slug in frozen.SLUG_ORDER:
        for lang in frozen.LANGUAGES:
            p = next(x for x in rec["pairs"]
                     if x["slug"] == slug and x["language"] == lang)
            lines.append(
                f"| {slug} | {lang} | {p['measurable']} | "
                f"{len(p['dedicated_counter_pass']['reached_k20'])} | "
                f"{len(p['merged_user_composition']['reached_k20'])} | "
                f"{', '.join(p['merge_buried_ids']) or '-'} | "
                f"{'**BURIED**' if p['merge_burial'] else '-'} |")
    lines += [
        "",
        "Counts are set cardinalities; exact id sets, ranks and the per-arm "
        "orders are in the machine record.",
        "",
        "## Frozen verdict",
        "",
        f"`{rec['verdict']}` (exit {rec['exit_code']}). "
        f"Measurable pairs: {agg['n_measurable_pairs']} / {agg['n_pairs']}. "
        f"Merge-burial pairs: {agg['n_merge_burial_pairs']} "
        f"{agg['merge_burial_pairs'] or ''}.",
        "",
        "## Controls",
        "",
    ]
    for c in rec["controls"]:
        mark = "PASS" if c["passed"] else "FAIL"
        lines.append(f"- **{c['gate']}** - {mark}: {c['detail']}")
    lines += [
        "",
        "## Relationship to prior cycles (no re-derivation)",
        "",
        "- `39587184968` measured the counter channel per language in INPUT "
        "order without the shipped reranker or a merged pool; not re-run.",
        "- `47238138383` measured counter-plan reach as a UNION over fr/de/it; "
        "not re-run.",
        "- `47292473016` measured merged-pool burial as a UNION over fr/de/it "
        "and published per-language cells; its union verdict is cited, not "
        "re-derived. This instrument's frozen verdict is the per-language "
        "COMPOSITION-REGRESSION cut that record did not decide.",
        "",
        "## Claim ceiling",
        "",
        rec["claim_ceiling"],
        "",
        "Posture stays fail-closed: `packet_admitted=false`, "
        "`machine_gate_ready=false`, `human_gate_ready=false`, "
        "`ready_for_owner_session=false`, `owner_decision_required=false`. "
        "Both DO-NOT-SERVE orders stand. No frozen bar moved.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=RUN_ID)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--product-root", default=None)
    ap.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = ap.parse_args(argv)
    out = args.out if args.out is not None else DEFAULT_OUT
    report = args.report if args.report is not None else DEFAULT_REPORT
    rc, rec = run(args.run_id, out, report, args.product_root,
                  args.repo_root.resolve())
    print(json.dumps({
        "run_id": rec.get("run_id"),
        "verdict": rec.get("verdict"),
        "exit_code": rec.get("exit_code"),
        "n_controls_passed": rec.get("n_controls_passed"),
        "n_controls": rec.get("n_controls"),
        "n_merge_burial_pairs": (rec.get("aggregate") or {}).get(
            "n_merge_burial_pairs"),
        "out": str(out),
    }, indent=1))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
