"""LexMachina Evaluation — v68 PIVOT cross-lingual counter-authority benchmark.

FREEZE-FIRST. The hypothesis
``evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json`` and
the freeze record ``..._FREEZE_V1.json`` are committed BEFORE the first
claim-bearing execution; the freeze pins this instrument and the hypothesis by
sha256. Nothing here edits the frozen retrieval spec, the accepted multilingual
suite, any bar, rubric, threshold or verdict contract.

Question (the one the v68 PIVOT left open)
------------------------------------------
Cycle 48875118218 returned NOT_YET_DISCRIMINATING for v68 item (2) and asked for a
PIVOT: the frozen 15-member post-repair family is invalid (14/15, no Italian) and
the packet-of-record is counter-vacuous. Cycle 48445475600 recorded the same
population-validity defect. The frozen 24-cell retrieval cache is the only frozen
population in this lane that carries all three languages and frozen known-counter
ids.

This benchmark executes PIVOT option (a): it pools the SAME frozen rows ACROSS
languages and reranks each question's multilingual pool once with each
language's own user query. It answers:

  H1 (added reach)  Does the cross-language pool surface a frozen known-counter
                    authority that the per-language path misses?
  H2 (no burial)    Does the cross-language pool bury any frozen known-counter
                    authority that the per-language path kept in the top-k?

It does NOT re-derive the closed per-cell retention result (47065210832), the
counter-channel value result (47280734286), the merged-bundle composition result
(47292473016), the D2 profile, the bypass diagnosis, v68 item (2) or the standing
falsification benchmark. It introduces no new threshold: k=20 is the frozen
primary k, and the cross-lingual sets are set comparisons, not a tuned score.

Exit codes: 0 NO_CROSSLINGUAL_DELTA | 1 falsified (added reach or burial)
            2 NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass)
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
    _gate,
    measure_ordering,
    mount_head,
    numeric_environment,
    oracle_ordering,
    presence_index,
    replay_cells,
    resolve_product_root,
    sha256_file,
    utc_now,
)

SCHEMA = "lex-evaluation-v68-pivot-crosslingual-counter-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "375b93c09416e2dbafa03346dffe6676c27df7e77dae409ab0297e017138c70f")
FREEZE_RELPATH = (
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1.json")
FREEZE_AMENDMENT_RELPATH = (
    "evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1_1_AMENDMENT.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
ACCEPTED_PROTOCOL_DIGEST = (
    "e1a0b18d23d18bd1aafe54a66329fd0b04cd6f95f794d3d0336e0d867af41b7e")

LANGUAGES = ("fr", "de", "it")
EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

CLAIM_CEILING = (
    "One narrow, relative, non-calibrated claim on the frozen 24-cell cache: on "
    "these rows, with these 28 frozen known-counter ids at k=20, the SHIPPED "
    "reranker applied to a cross-language FR+DE+IT pool does or does not surface "
    "known counter authority that the per-language path misses, and does or does "
    "not bury authority the per-language path kept. It does not claim absolute "
    "retrieval quality, that any frozen bar is met, serving readiness, packet "
    "admission, human_gate_ready (stays false), jurist utility, answer "
    "correctness, label soundness, or any property of live network retrieval "
    "(network_calls=0). The claim is scoped to the per-cell OCL rows "
    "(title+regeste+snippet), not the product's production full_text pipeline, "
    "and the MULTI pool is an offline proxy for the product's multi-channel union."
)

NO_FORBIDDEN_WORK = (
    "No universal-174k, citation-heritage, dense-embedding or cross-lingual-"
    "alignment benchmark is run. No d2_path_scope_probe, no D1-D4 classifier, "
    "no frozen-bar edit and no live OpenCaseLaw call."
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def cache_manifest(cache_dir: Path) -> tuple[str, int]:
    files = sorted(p for p in cache_dir.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        rel = str(p.relative_to(cache_dir))
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest(), len(files)


def build_decisions(rows: list[dict], raw_docs: list[dict]) -> list[dict]:
    """1:1 product-decision view carrying _src_index (same shape as 47065210832)."""
    decisions = []
    for i, (raw, row) in enumerate(zip(raw_docs, rows)):
        lang = str(row.get("language") or "")
        citation = (
            row.get(f"citation_string_{lang}")
            or row.get("citation_string_de")
            or row.get("docket_number")
            or ""
        )
        text = gates.row_text(raw)
        decisions.append({
            "decision_id": row["decision_id"],
            "court": row.get("court", ""),
            "language": lang,
            "score": row.get("relevance_score"),
            "title": "",
            "citation": citation,
            "regeste": "",
            "snippet": text,
            "full_text": text,
            "channels": ["search"],
            "_src_index": i,
        })
    return decisions


def rerank_order(rerank, query: str, rows: list[dict],
                 raw_docs: list[dict]) -> tuple[list[int], dict]:
    out = rerank({
        "query": query,
        "query_variants": [],
        "decisions": build_decisions(rows, raw_docs),
        "provenance": {},
    })
    decisions = list(out.get("decisions") or [])
    order = [int(d["_src_index"]) for d in decisions if "_src_index" in d]
    prov = (out.get("provenance") or {}).get("product_rerank") or {}
    return order, prov


def merged_baseline_pool(cells_map: dict, slug: str) -> tuple[list[dict], list[dict], dict]:
    """Union of the three frozen baseline cells, FR then DE then IT, dedup by id."""
    rows: list[dict] = []
    raw_docs: list[dict] = []
    seen: set[str] = set()
    lang_counts: dict[str, int] = {}
    for lang in LANGUAGES:
        cell = cells_map[(slug, "baseline", lang)]
        lang_counts[lang] = 0
        for raw, row in zip(cell["raw_docs"], cell["rows"]):
            core = frozen.alnum_core(row.get("decision_id")
                                     or row.get("canonical_decision_id")
                                     or "")
            if not core:
                core = f"noid::{lang}::{len(rows)}"
            if core in seen:
                continue
            seen.add(core)
            rows.append(row)
            raw_docs.append(raw)
            lang_counts[lang] += 1
    return rows, raw_docs, lang_counts


def reach_set(gt_ids: list[str], rows: list[dict], order: list[int],
              k: int = K_PRIMARY) -> tuple[set[str], dict]:
    index = presence_index(rows)
    measured = measure_ordering(gt_ids, index, order, k)
    reached = {g for g, r in (measured["ranks"] or {}).items()
               if r is not None and r < k}
    return reached, measured


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #

def run(run_id: str, out: Path, mount_arg: str | None, repo: Path) -> tuple[int, dict]:
    spec_path = repo / SPEC_RELPATH
    hyp_path = repo / HYPOTHESIS_RELPATH
    freeze_path = repo / FREEZE_RELPATH
    cache_dir = repo / CACHE_RELDIR

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": ("python3 -m "
                        "evaluation.v68_pivot_crosslingual_counter_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "accepted_protocol_digest": ACCEPTED_PROTOCOL_DIGEST,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "no_new_thresholds": True,
        "no_universal_174k_benchmarks": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "claim_ceiling": CLAIM_CEILING,
        "numeric_environment": numeric_environment(),
        "controls": [], "questions": [], "claim": {},
        "rehash_before_execution": {}, "rehash_after_execution": {},
        "language_ledger": {},
    }

    # ---- pre-execution pins -------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
        manifest_sha, n_cache = cache_manifest(cache_dir)
    except OSError as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"pin file unreadable: {exc}"
        return EXIT_NOT_MEASURED, record

    record["rehash_before_execution"] = {
        "hypothesis_sha256": hyp_sha, "spec_sha256": spec_sha,
        "cache_manifest_sha256": manifest_sha, "n_cache_files": n_cache,
        "hypothesis_matches_freeze_pin": hyp_sha == HYPOTHESIS_SHA256,
        "spec_matches_pin": spec_sha == SPEC_SHA256,
        "cache_manifest_matches_pin": manifest_sha == CACHE_MANIFEST_SHA256,
        "freeze_record_present": freeze_path.is_file(),
    }
    if not (hyp_sha == HYPOTHESIS_SHA256 and spec_sha == SPEC_SHA256
            and manifest_sha == CACHE_MANIFEST_SHA256):
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = "a frozen digest drifted before execution"
        return EXIT_NOT_MEASURED, record

    try:
        spec = frozen.load_frozen()
        c1 = _gate("C1_frozen_spec_digest", True,
                   "frozen.load_frozen() accepted the spec and the on-disk sha "
                   "matches the pre-execution pin", spec_sha256=spec_sha)
    except Exception as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"frozen spec failure: {exc}"
        return EXIT_NOT_MEASURED, record

    # ---- product import ------------------------------------------------ #
    mount = resolve_product_root(mount_arg)
    rerank = None
    if mount is None:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = ("product.query.relevance not importable: no product "
                           "mount found")
        return EXIT_NOT_MEASURED, record
    sys.path.insert(0, str(mount))
    try:
        from product.query.relevance import rerank_product_bundle  # type: ignore
        rerank = rerank_product_bundle
        import_error = None
    except Exception as exc:
        import_error = f"{type(exc).__name__}: {exc}"
    record["product_mount"] = str(mount)
    record["product_mount_head"] = mount_head(mount)
    record["product_import_error"] = import_error
    if rerank is None:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"product import failed: {import_error}"
        return EXIT_NOT_MEASURED, record

    # ---- offline replay ------------------------------------------------ #
    try:
        cells, replay_meta = replay_cells(spec, cache_dir)
        cells_b, _ = replay_cells(spec, cache_dir)
    except Exception as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"offline replay failed: {type(exc).__name__}: {exc}"
        return EXIT_NOT_MEASURED, record
    record["replay"] = replay_meta

    cells_map = {(c["slug"], c["channel"], c["language"]): c for c in cells}
    replay_identical = all(
        [r["decision_id"] for r in a["rows"]] == [r["decision_id"] for r in b["rows"]]
        for a, b in zip(cells, cells_b))

    # C2 cache raw-sha rehash + alignment
    c2_bad = [c["query_key"] for c in cells
              if c["status"] != 200 or not c["from_cache"]
              or c["cache_body_rehash"] != c["raw_sha256"]
              or c["cache_body_sha256_field"] != c["raw_sha256"]
              or not c["rows_aligned"]]
    record["controls"].append(_gate(
        "C2_cache_raw_sha_rehash", not c2_bad,
        "" if not c2_bad else f"cache/re-hash/alignment mismatch: {c2_bad}",
        n_cells=len(cells), offenders=c2_bad))

    # ---- measure ------------------------------------------------------- #
    questions = {q["slug"]: q for q in spec["questions"]}
    any_present = False
    determinism_ok = True
    total_elapsed = 0.0
    max_elapsed = 0.0
    for slug, question in questions.items():
        gt_ids = [str(c["id"]) for c in (question.get("known_counter_ids") or [])]
        q_rec: dict[str, Any] = {
            "slug": slug, "gt_ids": gt_ids, "arms": {},
            "own_union": [], "multi_union": [], "crosslingual_added": [],
            "crosslingual_buried_by_lang": {},
            "language_specific_input": [],
        }
        present_union: set[str] = set()
        for lang in LANGUAGES:
            own_cell = cells_map[(slug, "baseline", lang)]
            own_rows, own_raw = own_cell["rows"], own_cell["raw_docs"]
            multi_rows, multi_raw, lang_counts = merged_baseline_pool(cells_map, slug)

            t0 = time.perf_counter()
            own_order, own_prov = rerank_order(rerank, own_cell["query"],
                                               own_rows, own_raw)
            own_order_b, _ = rerank_order(rerank, own_cell["query"],
                                          own_rows, own_raw)
            multi_order, multi_prov = rerank_order(rerank, own_cell["query"],
                                                   multi_rows, multi_raw)
            multi_order_b, _ = rerank_order(rerank, own_cell["query"],
                                            multi_rows, multi_raw)
            elapsed = time.perf_counter() - t0
            total_elapsed += elapsed
            max_elapsed = max(max_elapsed, elapsed)
            determinism_ok = determinism_ok and own_order == own_order_b \
                and multi_order == multi_order_b

            own_reach, own_measured = reach_set(gt_ids, own_rows, own_order)
            multi_reach, multi_measured = reach_set(gt_ids, multi_rows, multi_order)
            own10, _ = reach_set(gt_ids, own_rows, own_order, K_SECONDARY)
            multi10, _ = reach_set(gt_ids, multi_rows, multi_order, K_SECONDARY)
            present_union |= set(own_measured["ranks"])
            if own_measured["n_present"] or multi_measured["n_present"]:
                any_present = True

            # liveness probes (empty zeroes; oracle reaches every present id)
            empty = measure_ordering(gt_ids, presence_index(own_rows), [], K_PRIMARY)
            oracle_own = measure_ordering(
                gt_ids, presence_index(own_rows),
                oracle_ordering(own_rows, gt_ids), K_PRIMARY)
            oracle_multi = measure_ordering(
                gt_ids, presence_index(multi_rows),
                oracle_ordering(multi_rows, gt_ids), K_PRIMARY)

            q_rec["arms"][lang] = {
                "own_rows": len(own_rows), "multi_rows": len(multi_rows),
                "multi_lang_counts": lang_counts,
                "own_reach": sorted(own_reach),
                "multi_reach": sorted(multi_reach),
                "own_reach_k10": sorted(own10),
                "multi_reach_k10": sorted(multi10),
                "own_present": own_measured["n_present"],
                "multi_present": multi_measured["n_present"],
                "own_reach_count": len(own_reach),
                "multi_reach_count": len(multi_reach),
                "crosslingual_buried": sorted(own_reach - multi_reach),
                "crosslingual_added_vs_own_lang": sorted(multi_reach - own_reach),
                "own_order_first20": own_order[:K_PRIMARY],
                "multi_order_first20": multi_order[:K_PRIMARY],
                "liveness_empty_hits": empty["hits"],
                "liveness_oracle_own_hits": oracle_own["hits"],
                "liveness_oracle_own_present": oracle_own["n_present"],
                "liveness_oracle_multi_hits": oracle_multi["hits"],
                "liveness_oracle_multi_present": oracle_multi["n_present"],
                "own_rerank_provenance": own_prov,
                "multi_rerank_provenance": multi_prov,
            }
            q_rec["crosslingual_buried_by_lang"][lang] = sorted(
                own_reach - multi_reach)

        for lang in LANGUAGES:
            q_rec["own_union"] = sorted(set(q_rec["own_union"])
                                        | set(q_rec["arms"][lang]["own_reach"]))
            q_rec["multi_union"] = sorted(set(q_rec["multi_union"])
                                          | set(q_rec["arms"][lang]["multi_reach"]))
        q_rec["crosslingual_added"] = sorted(
            set(q_rec["multi_union"]) - set(q_rec["own_union"]))

        # H3 reported-only: ids present in exactly one language's OWN input
        present_by_lang = {}
        for lang in LANGUAGES:
            cell = cells_map[(slug, "baseline", lang)]
            idx = presence_index(cell["rows"])
            present_by_lang[lang] = {g for g in gt_ids
                                     if idx.get(frozen.alnum_core(g))}
        for gid in gt_ids:
            n = sum(1 for lang in LANGUAGES if gid in present_by_lang[lang])
            if n == 1:
                q_rec["language_specific_input"].append(gid)
        q_rec["language_specific_input"] = sorted(q_rec["language_specific_input"])
        q_rec["input_present_by_lang"] = {
            lang: sorted(present_by_lang[lang]) for lang in LANGUAGES}
        record["questions"].append(q_rec)

    # ---- controls ------------------------------------------------------ #
    record["controls"].append(c1)
    record["controls"].append(_gate(
        "C3_non_vacuity", any_present,
        "" if any_present else "no frozen known-counter id present in any baseline pool",
        n_gt_ids=sum(len(q.get("known_counter_ids") or [])
                     for q in questions.values())))
    record["controls"].append(_gate(
        "C4_deterministic_replay_and_rerank", replay_identical and determinism_ok,
        "" if (replay_identical and determinism_ok) else
        "a replay or shipped-reranker execution disagreed",
        replay_identical=replay_identical, rerank_identical=determinism_ok))

    accepted_record = [{"slug": c["slug"], "status": c["status"],
                        "rows": c["rows"], "query_key": c["query_key"],
                        "language": c["language"]}
                       for c in cells if c["channel"] == "baseline"]
    c5_rows = [gates.source_rows_valid(q, accepted_record)
               for q in questions.values()]
    c5_ok = all(g["passed"] for g in c5_rows)
    c5b_dup = [gates.unique_ids(q, accepted_record) for q in questions.values()]
    record["controls"].append(_gate(
        "C5_source_validity_blocking", c5_ok,
        "" if c5_ok else "accepted source_rows_valid predicate failed",
        gates=[g["gate"] for g in c5_rows],
        offenders=[g for g in c5_rows if not g["passed"]][:6]))
    record["controls"].append(_gate(
        "C8_duplicates_reported_only",
        all(g["passed"] for g in c5b_dup),
        "REPORTED_ONLY: duplicate alnum cores are a known property of the frozen "
        "cache and affect every arm identically",
        duplicate_gates=[g["gate"] for g in c5b_dup],
        offenders=[g for g in c5b_dup if not g["passed"]][:6],
        reported_only=True))

    c6_ok = all(c["from_cache"] for c in cells)
    record["controls"].append(_gate(
        "C6_offline_no_network", c6_ok,
        "" if c6_ok else "a cell was not cache-served",
        network_calls=0))

    # C9 metric liveness over all questions/arms
    c9_bad = []
    for q_rec in record["questions"]:
        for lang in LANGUAGES:
            a = q_rec["arms"][lang]
            if a["liveness_empty_hits"] != 0:
                c9_bad.append(f"{q_rec['slug']}:{lang}:empty")
            if a["liveness_oracle_own_hits"] != a["liveness_oracle_own_present"]:
                c9_bad.append(f"{q_rec['slug']}:{lang}:oracle_own")
            if a["liveness_oracle_multi_hits"] != a["liveness_oracle_multi_present"]:
                c9_bad.append(f"{q_rec['slug']}:{lang}:oracle_multi")
    record["controls"].append(_gate(
        "C9_metric_liveness", not c9_bad,
        "" if not c9_bad else f"liveness failure: {c9_bad[:6]}",
        offenders=c9_bad[:12]))

    # C10 merged pool non-vacuous
    c10_bad = []
    for q_rec in record["questions"]:
        for lang in LANGUAGES:
            a = q_rec["arms"][lang]
            if set(a["multi_lang_counts"]) != set(LANGUAGES) \
                    or a["multi_lang_counts"].get(lang, 0) == 0 \
                    or a["multi_rows"] <= a["own_rows"]:
                c10_bad.append(q_rec["slug"])
                break
    record["controls"].append(_gate(
        "C10_merged_pool_nonvacuous", not c10_bad,
        "" if not c10_bad else f"merged pool not cross-lingually populated: {c10_bad}",
        offenders=c10_bad))

    # C11 static forbidden-work scan (AST: imports/calls, not disclosure prose)
    import ast as _ast
    src = Path(__file__).read_text(encoding="utf-8")
    tree = _ast.parse(src)
    imported: set[str] = set()
    called: set[str] = set()
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Import):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, _ast.ImportFrom):
            if node.module:
                imported.add(node.module)
        elif isinstance(node, _ast.Call):
            fn = node.func
            if isinstance(fn, _ast.Name):
                called.add(fn.id)
            elif isinstance(fn, _ast.Attribute):
                called.add(fn.attr)
    forbidden_modules = {
        "evaluation.d2_path_scope_probe",
        "evaluation.mapping_free_recall_falsifier",
        "evaluation.counter_evidence_quality_benchmark",
        "evaluation.fast_mvp_current_head_ca_falsifier",
    }
    forbidden_calls = {"d2_path_scope_probe", "run_mapping_free_falsifier",
                       "measure_content_defects", "score_content_defects"}
    bad_imports = sorted(m for m in imported
                         if m in forbidden_modules or m.endswith("174k"))
    bad_calls = sorted(c for c in called if c in forbidden_calls)
    forbidden = bad_imports + bad_calls
    record["controls"].append(_gate(
        "C11_no_forbidden_work", not forbidden,
        "" if not forbidden else f"forbidden import/call present: {forbidden}",
        forbidden_imports=bad_imports, forbidden_calls=bad_calls,
        note="AST import/call scan; disclosure prose naming forbidden work is "
             "not itself an execution of that work"))

    # ---- verdict ------------------------------------------------------- #
    non_vacuous = any_present
    burial = any(q["crosslingual_buried_by_lang"][lang]
                 for q in record["questions"] for lang in LANGUAGES)
    added = any(q["crosslingual_added"] for q in record["questions"])
    blocking_ok = all(c.get("passed") for c in record["controls"]
                      if not (c.get("measured") or {}).get("reported_only"))

    if not non_vacuous or not blocking_ok:
        verdict, exit_code = "NOT_MEASURED_VACUOUS", EXIT_NOT_MEASURED
    elif burial:
        verdict, exit_code = "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY", EXIT_FALSIFIED
    elif added:
        verdict, exit_code = "PRODUCT_MISSES_CROSSLINGUAL_COUNTER_AUTHORITY", EXIT_FALSIFIED
    else:
        verdict, exit_code = "NO_CROSSLINGUAL_DELTA", EXIT_OK

    record["claim"] = {
        "rule": ("H2 no burial on every question/language; H1 no cross-lingual "
                 "added reach on every question -> NO_CROSSLINGUAL_DELTA"),
        "n_questions": len(record["questions"]),
        "n_gt_ids": sum(len(q["gt_ids"]) for q in record["questions"]),
        "any_known_counter_present": any_present,
        "crosslingual_added_by_question": {
            q["slug"]: q["crosslingual_added"] for q in record["questions"]},
        "crosslingual_buried_by_question_lang": {
            q["slug"]: q["crosslingual_buried_by_lang"] for q in record["questions"]},
        "verdict": verdict,
    }
    record["language_ledger"] = {
        "languages": list(LANGUAGES),
        "claim_channel": "baseline",
        "language_specific_input_by_question": {
            q["slug"]: q["language_specific_input"] for q in record["questions"]},
        "query_languages_present": list(LANGUAGES),
    }
    record["rerank_latency_reported_only"] = {
        "arms": len(record["questions"]) * len(LANGUAGES) * 2,
        "total_seconds": round(total_elapsed, 6),
        "max_single_arm_seconds": round(max_elapsed, 6),
        "threshold_applied": False,
        "note": "no latency bar exists in the frozen spec; published for the "
                "lane's latency requirement only",
    }
    record["verdict"] = verdict
    record["exit_code"] = exit_code

    # ---- post-execution pins ------------------------------------------ #
    try:
        record["rehash_after_execution"] = {
            "hypothesis_sha256": sha256_file(hyp_path),
            "spec_sha256": sha256_file(spec_path),
            "cache_manifest_sha256": cache_manifest(cache_dir)[0],
            "mount_head_after": mount_head(mount),
            "hypothesis_unchanged": sha256_file(hyp_path) == HYPOTHESIS_SHA256,
            "spec_unchanged": sha256_file(spec_path) == SPEC_SHA256,
            "cache_manifest_unchanged": cache_manifest(cache_dir)[0] == CACHE_MANIFEST_SHA256,
        }
    except OSError as exc:
        record["rehash_after_execution"] = {"error": str(exc)}
    c7_ok = (record["rehash_after_execution"].get("hypothesis_unchanged") is True
             and record["rehash_after_execution"].get("spec_unchanged") is True
             and record["rehash_after_execution"].get("cache_manifest_unchanged") is True
             and record["rehash_after_execution"].get("mount_head_after")
             == record.get("product_mount_head"))
    record["controls"].append(_gate(
        "C7_pins_before_after", c7_ok,
        "" if c7_ok else "a pin or the product mount head moved during execution",
        **record["rehash_after_execution"]))
    if not c7_ok and exit_code == EXIT_OK:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return record["exit_code"], record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--product-root", default=None)
    ap.add_argument("--calibrate", action="store_true",
                    help="structural readiness only; prints no reach value")
    args = ap.parse_args(argv)
    repo = REPO_ROOT
    out = args.out or (repo / "results" / "evaluation"
                       / "v68_pivot_crosslingual_counter" / f"{args.run_id}.json")
    if args.calibrate:
        spec = frozen.load_frozen()
        cells, meta = replay_cells(spec, repo / CACHE_RELDIR)
        cmap = {(c["slug"], c["channel"], c["language"]): c for c in cells}
        report = {"n_cells": len(cells), "statuses": meta["statuses"],
                  "pools": {}}
        for slug in (q["slug"] for q in spec["questions"]):
            rows, raw, counts = merged_baseline_pool(cmap, slug)
            report["pools"][slug] = {
                "own_rows": len(cmap[(slug, "baseline", "fr")]["rows"]),
                "merged_rows": len(rows),
                "lang_counts": counts,
            }
        print(json.dumps(report, indent=2))
        return 0
    exit_code, record = run(args.run_id, out, args.product_root, repo)
    print(json.dumps({"run_id": args.run_id, "verdict": record.get("verdict"),
                      "exit_code": exit_code, "out": str(out),
                      "product_mount_head": record.get("product_mount_head")},
                     indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
