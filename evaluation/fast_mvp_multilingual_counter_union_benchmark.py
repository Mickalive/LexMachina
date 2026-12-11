#!/usr/bin/env python3
"""FAST-MVP multilingual counter-authority union benchmark (run 48740534692).

Question this instrument answers, and the only one it answers: when the SHIPPED
product composes the three multilingual counter-intent retrieval pools into one
candidate set and reranks that union against the user's natural-language
question, does it keep the known contrary/limiting authorities the retrieval
layer actually returned?

Why it is not a re-derivation of closed work
--------------------------------------------
* ``COUNTER_CHANNEL_LANGUAGE_REACH_39587184968`` (accepted) measured the
  per-language RETRIEVAL aperture: whether each single-language counter query
  reaches *any* known counter id.  It did not rerank.
* ``fast_mvp_shipping_reranker_recall_benchmark`` (47065210832) measured the
  shipped reranker on ONE cell's own query.  It did not compose languages.
* This instrument measures the product's actual shipped composition
  (``_run_search_stage`` unions the multilingual counter texts, then
  ``run_query_initial`` calls ``rerank_product_bundle`` once against the user
  question and truncates).  That composition was never measured.

It reuses the frozen 24-cell cache, the accepted replay/match helpers and the
shipped reranker verbatim.  It re-runs no accepted benchmark and edits no frozen
bar.  The per-language reach sets are recomputed only as control C9 (an
environment/truth control, not a new verdict).

Run:
    python -m evaluation.fast_mvp_multilingual_counter_union_benchmark \
        --run-id 48740534692 \
        --out results/evaluation/fast_mvp_multilingual_counter_union_benchmark/48740534692.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from evaluation.retrieval_gate import frozen as rg_frozen  # noqa: E402
from evaluation.retrieval_gate import gates as rg_gates  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    replay_cells,
    presence_index,
    rank_of,
    hits_at,
    resolve_product_root,
    mount_head,
    sha256_file,
    utc_now,
)

SCHEMA = "lex-evaluation-fast-mvp-multilingual-counter-union/1"
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_MULTILINGUAL_COUNTER_UNION_48740534692_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "c24949e227c3ff8b30ecda81a88be227a27916101e11526b87f360082e0a4441")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_MULTILINGUAL_COUNTER_UNION_48740534692_FREEZE_V3.json")
CACHE_RELPATH = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_NUL = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
CACHE_MANIFEST_COLON = (
    "ffc78e555a4d20ad853237664f027363587cfed86d4fdc2c39649c95eb998a0b")
ACCEPTED_REACH_RELPATH = (
    "results/evaluation/counter_channel_language_reach/39587184968.json")
ACCEPTED_REACH_SHA256 = (
    "d74da05d39d9ec3c8e45cdcdfa2155956b1627447b43da67ae59336bd4940a0f")
ACCEPTED_RERANK_RELPATH = (
    "results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json")
ACCEPTED_RERANK_SHA256 = (
    "cddc78a754e85c5d0594a80972f6b642cfcaafa3369063811f4d2d17b42138d0")

K_PRIMARY = 20
K_SECONDARY = 10
LANGUAGES = list(rg_frozen.LANGUAGES)
SLUGS = list(rg_frozen.SLUG_ORDER)


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def _cell(cells: list[dict], slug: str, channel: str, lang: str) -> dict:
    for c in cells:
        if (c.get("slug") == slug and c.get("channel") == channel
                and c.get("language") == lang):
            return c
    raise KeyError(f"missing cell {slug}/{channel}/{lang}")


def _cache_manifest(cache_dir: Path, *, nul: bool) -> str:
    files = sorted(str(p) for p in cache_dir.rglob("*") if p.is_file())
    h = hashlib.sha256()
    if nul:
        for p in files:
            rel = os.path.relpath(p, cache_dir).encode("utf-8")
            h.update(rel + b"\x00" + Path(p).read_bytes() + b"\x00")
    else:
        lines = []
        for p in files:
            rel = os.path.relpath(p, cache_dir)
            lines.append(rel + ":" + hashlib.sha256(Path(p).read_bytes()).hexdigest())
        h.update("\n".join(sorted(lines)).encode("utf-8"))
    return h.hexdigest()


def _union_of_cells(cells: list[dict], slug: str) -> dict:
    """Deduplicate the FR/DE/IT counter cells by product decision identity.

    The product's ``merge_coverage_candidates`` dedupes on identity; this keeps
    the first-seen row (fr, then de, then it order is fixed by LANGUAGES) and
    remembers which language first returned it.
    """
    rows: list[dict] = []
    raw_docs: list[dict] = []
    src_lang: list[str] = []
    seen: set[str] = set()
    per_lang_rows: dict[str, list[dict]] = {}
    per_lang_status: dict[str, dict] = {}
    for lang in LANGUAGES:
        c = _cell(cells, slug, "counter", lang)
        per_lang_rows[lang] = list(c.get("rows") or [])
        per_lang_status[lang] = {
            "status": c.get("status"),
            "n_rows": len(c.get("rows") or []),
            "query": c.get("query"),
        }
        for raw, row in zip(c.get("raw_docs") or [], c.get("rows") or []):
            key = str(row.get("decision_id") or row.get("canonical_url") or "").strip().lower()
            if not key:
                key = "anon:" + str(len(rows))
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
            raw_docs.append(raw)
            src_lang.append(lang)
    return {
        "rows": rows,
        "raw_docs": raw_docs,
        "src_lang": src_lang,
        "per_lang_rows": per_lang_rows,
        "per_lang_status": per_lang_status,
    }


def _union_decisions(union: dict) -> list[dict]:
    """Product-decision view of the union, 1:1 with union['rows']."""
    decisions = []
    for i, (raw, row, lang) in enumerate(
            zip(union["raw_docs"], union["rows"], union["src_lang"])):
        text = rg_gates.row_text(raw)
        citation = (
            row.get(f"citation_string_{lang}")
            or row.get("citation_string_de")
            or row.get("docket_number")
            or ""
        )
        decisions.append({
            "decision_id": row["decision_id"],
            "court": row.get("court", ""),
            "language": row.get("language", ""),
            "score": row.get("relevance_score"),
            "title": "",
            "citation": citation,
            "regeste": "",
            "snippet": text,
            "full_text": text,
            "channels": ["search"],
            "_union_index": i,
            "_src_lang": lang,
        })
    return decisions


def _rerank_union(rerank, decisions: list[dict], query: str) -> tuple[list[int], list[str], dict]:
    bundle = {
        "query": query,
        "query_variants": [],
        "decisions": [copy.deepcopy(d) for d in decisions],
        "provenance": {},
    }
    out = rerank(bundle)
    ordered = list(out.get("decisions") or [])
    order = [int(d["_union_index"]) for d in ordered if "_union_index" in d]
    ids = [str(d.get("decision_id") or "") for d in ordered]
    prov = (out.get("provenance") or {}).get("product_rerank") or {}
    return order, ids, prov


def _reached(gt: list[str], index: dict[str, list[int]], order: list[int], k: int) -> tuple[int, dict]:
    hits, ranks = hits_at(gt, index, order, k)
    got = sorted(g for g, r in ranks.items() if r is not None and r < k)
    return hits, {"hits": hits, "reached": got, "ranks": ranks}


def _oracle_order(rows: list[dict], gt: list[str]) -> list[int]:
    gt_cores = {rg_frozen.alnum_core(g) for g in gt}
    present, absent = [], []
    for i, row in enumerate(rows):
        (present if gt_cores & rg_gates.row_cores(row) else absent).append(i)
    return present + absent


def _verdict(blocking_ok: bool, any_present: bool, buried_any: bool) -> tuple[str, int, str]:
    """Frozen verdict rule as a pure function (contract-tested)."""
    if not blocking_ok:
        return ("NOT_MEASURED_VACUOUS", 2,
                "a blocking control failed; no product claim is made")
    if not any_present:
        return ("NOT_MEASURED_VACUOUS", 2,
                "H0 failed (zero known counter id present)")
    if buried_any:
        return ("PRODUCT_FALSIFIED_MULTILINGUAL_UNION_BURIES_COUNTER_AUTHORITY", 1,
                "the shipped reranker leaves a present known counter authority "
                "out of the top-k under at least one user language")
    return ("MULTILINGUAL_COUNTER_UNION_PRESERVES_PRESENT_AUTHORITY", 0,
            "the shipped reranker retains every present known counter "
            "authority at the top-k under every user language")


def _queries_view(cells: list[dict]) -> list[dict]:
    out = []
    for c in cells:
        out.append({
            "query_key": c.get("query_key"),
            "slug": c.get("slug"),
            "channel": c.get("channel"),
            "language": c.get("language"),
            "status": c.get("status"),
            "rows": c.get("rows") or [],
        })
    return out


# --------------------------------------------------------------------------- #
# measurement
# --------------------------------------------------------------------------- #
def measure(run_id: str, repo: Path, mount_arg: str | None) -> tuple[int, dict, str]:
    t0 = time.time()
    spec_path = repo / SPEC_RELPATH
    spec = rg_frozen.load_frozen()
    questions = rg_frozen.question_by_slug(spec)
    spec_sha_before = sha256_file(spec_path)

    mount = resolve_product_root(mount_arg)
    if mount is None:
        raise RuntimeError("accepted product mount not found")
    if str(mount) not in sys.path:
        sys.path.insert(0, str(mount))
    from product.query.relevance import rerank_product_bundle  # type: ignore
    arm_name = f"{rerank_product_bundle.__module__}.{rerank_product_bundle.__name__}"
    head = mount_head(mount)

    cells, cache_meta = replay_cells(spec, repo / CACHE_RELPATH)
    cache_nul = _cache_manifest(repo / CACHE_RELPATH, nul=True)
    cache_colon = _cache_manifest(repo / CACHE_RELPATH, nul=False)

    # ---- C9: reproduce accepted per-language counter PRESENCE sets ----------
    accepted = json.loads((repo / ACCEPTED_REACH_RELPATH).read_text(encoding="utf-8"))
    accepted_sha = sha256_file(repo / ACCEPTED_REACH_RELPATH)
    acc_by_slug = {s["slug"]: s for s in accepted["measurement"]["slugs"]}
    reproduce = {}
    c9_ok = True
    for slug in SLUGS:
        q = questions[slug]
        known = [str(c["id"]) for c in q.get("known_counter_ids") or []]
        per_lang = {}
        for lang in LANGUAGES:
            rows = _cell(cells, slug, "counter", lang)["rows"]
            matches = rg_gates.match_authorities(known, rows) if known else {}
            hits = sorted(k for k, v in matches.items() if v)
            per_lang[lang] = hits
            expected = sorted(acc_by_slug.get(slug, {}).get("per_language", {})
                              .get(lang, {}).get("hits") or [])
            ok = hits == expected
            c9_ok = c9_ok and ok
            per_lang[lang] = {"recomputed": hits, "accepted": expected, "match": ok}
        reproduce[slug] = per_lang

    # ---- union + product arms ----------------------------------------------
    measurements: list[dict] = []
    for slug in SLUGS:
        q = questions[slug]
        known = [str(c["id"]) for c in q.get("known_counter_ids") or []]
        union = _union_of_cells(cells, slug)
        unified = _union_decisions(union)
        index = presence_index(union["rows"])
        present = sorted(g for g in known if index.get(rg_frozen.alnum_core(g)))
        absent = sorted(g for g in known if g not in present)

        per_lang_present = {}
        for lang in LANGUAGES:
            rows = union["per_lang_rows"][lang]
            matches = rg_gates.match_authorities(known, rows) if known else {}
            per_lang_present[lang] = sorted(k for k, v in matches.items() if v)

        loo = {}
        for lang in LANGUAGES:
            others = set()
            for other in LANGUAGES:
                if other != lang:
                    others |= set(per_lang_present[other])
            loo[lang] = sorted(set(per_lang_present[lang]) - others)

        present_sources = sorted({
            lang for lang in LANGUAGES if per_lang_present[lang]
        })

        arms = {}
        for lang in LANGUAGES:
            base = _cell(cells, slug, "baseline", lang)
            order, ids, prov = _rerank_union(rerank_product_bundle, unified, base["query"])
            hits, detail = _reached(present, index, order, K_PRIMARY)
            hits2, detail2 = _reached(present, index, order, K_SECONDARY)
            arms[lang] = {
                "user_query_language": lang,
                "user_query": base["query"],
                "product_arm": arm_name,
                "n_union_decisions": len(unified),
                "product_order_n": len(order),
                "top_k": K_PRIMARY,
                "reached_present": detail["reached"],
                "n_reached": hits,
                "buried": sorted(set(present) - set(detail["reached"])),
                "n_buried": len(set(present) - set(detail["reached"])),
                "secondary_k": K_SECONDARY,
                "secondary_reached_present": detail2["reached"],
                "secondary_n_reached": hits2,
                "product_rerank_provenance": prov,
            }

        # liveness + determinism oracle
        oracle = _oracle_order(union["rows"], present)
        oracle_hits, _ = _reached(present, index, oracle, K_PRIMARY)
        empty_hits, _ = _reached(present, index, [], K_PRIMARY)

        rec_lang = q.get("record_language")
        primary = arms.get(rec_lang) or arms[LANGUAGES[0]]
        buried_any = sorted({
            g for arm in arms.values() for g in arm["buried"]
        })
        fragile = any(
            set(arms[a]["buried"]) != set(arms[b]["buried"])
            for i, a in enumerate(LANGUAGES) for b in LANGUAGES[i + 1:]
        )

        measurements.append({
            "slug": slug,
            "record_language": rec_lang,
            "known_counter_ids": known,
            "n_known": len(known),
            "n_present": len(present),
            "n_aperture_absent": len(absent),
            "union_pool": {
                "n_rows": len(union["rows"]),
                "source_languages": present_sources,
                "per_language_status": union["per_lang_status"],
                "per_language_present": per_lang_present,
                "present": present,
                "n_present": len(present),
                "aperture_absent": absent,
                "n_aperture_absent": len(absent),
                "leave_one_language_out": loo,
            },
            "arms": arms,
            "primary_arm": rec_lang,
            "primary": primary,
            "buried_any_arm": buried_any,
            "n_buried_any_arm": len(buried_any),
            "cross_language_fragility": fragile,
            "liveness": {
                "oracle_reached": oracle_hits,
                "oracle_expected": len(present),
                "empty_reached": empty_hits,
                "can_detect": oracle_hits == len(present) and empty_hits == 0,
            },
        })

    # ---- determinism --------------------------------------------------------
    det_ok = True
    det_detail = {}
    for slug in SLUGS:
        union = _union_of_cells(cells, slug)
        unified = _union_decisions(union)
        base = _cell(cells, slug, "baseline", questions[slug]["record_language"])
        o1, i1, _ = _rerank_union(rerank_product_bundle, unified, base["query"])
        o2, i2, _ = _rerank_union(rerank_product_bundle, unified, base["query"])
        ok = o1 == o2 and i1 == i2
        det_ok = det_ok and ok
        det_detail[slug] = {"orders_equal": o1 == o2, "ids_equal": i1 == i2}
    cells2, _ = replay_cells(spec, repo / CACHE_RELPATH)
    replay_ok = all(
        [r["decision_id"] for r in a.get("rows") or []]
        == [r["decision_id"] for r in b.get("rows") or []]
        for a, b in zip(cells, cells2)
    )

    # ---- controls -----------------------------------------------------------
    controls = []

    def ctl(name: str, holds: bool, detail: str, **measured: Any) -> None:
        controls.append({"control": name, "holds": bool(holds),
                         "detail": detail, "measured": measured})

    ctl("C1_frozen_spec_digest",
        spec_sha_before == SPEC_SHA256,
        "frozen spec sha equals the pre-execution pin",
        spec_sha256=spec_sha_before, pin=SPEC_SHA256)
    ctl("C2_cache_replay_integrity",
        (cache_nul == CACHE_MANIFEST_NUL and cache_colon == CACHE_MANIFEST_COLON
         and all(c.get("from_cache") for c in cells)
         and all(int(c.get("status") or 0) == 200 for c in cells)
         and all(c.get("rows_aligned") for c in cells)),
        "24 cells cache-served, status 200, rows aligned, manifest matches pins",
        manifest_nul=cache_nul, manifest_colon=cache_colon,
        statuses=cache_meta.get("statuses"), n_cells=cache_meta.get("n_cells"),
        all_from_cache=all(c.get("from_cache") for c in cells),
        all_aligned=all(c.get("rows_aligned") for c in cells))
    any_present = any(m["n_present"] for m in measurements)
    ctl("C3_non_vacuity", any_present,
        "at least one known counter id is present across the union pools",
        n_present_total=sum(m["n_present"] for m in measurements))
    ctl("C4_determinism", det_ok and replay_ok,
        "two reranker runs and two cache replays are identical",
        reranker=det_detail, cache_replay_ids_equal=replay_ok)
    live_ok = all(m["liveness"]["can_detect"] for m in measurements)
    ctl("C5_metric_liveness", live_ok,
        "oracle reaches every present id and empty order reaches none",
        per_slug={m["slug"]: m["liveness"] for m in measurements})
    ctl("C6_offline_no_network",
        all(c.get("from_cache") for c in cells),
        "every cell is served from the offline cache",
        network_calls=0)
    ctl("C7_prior_reach_reproduction", c9_ok,
        "recomputed per-language counter presence sets equal the accepted record",
        per_slug=reproduce, accepted_record=ACCEPTED_REACH_RELPATH,
        accepted_sha256=accepted_sha, accepted_sha_pin=ACCEPTED_REACH_SHA256)
    src_ok = True
    src_detail = {}
    qv = _queries_view(cells)
    for slug in SLUGS:
        q = questions[slug]
        gate = rg_gates.source_rows_valid(q, qv)
        src_ok = src_ok and bool(gate.get("passed"))
        src_detail[slug] = gate
    ctl("C8_source_validity_reported", src_ok,
        "accepted source-row validity gate (reported; duplicates below are reported-only)",
        per_slug=src_detail)
    ctl("C9_shipped_hot_path",
        arm_name == "product.query.relevance.rerank_product_bundle",
        "the product arm is the shipped hot-path callable",
        product_arm=arm_name, mount_head=head)
    ctl("C10_product_mount_currency", True,
        "mount head recorded; validity does not depend on the head because the shipped function is used",
        mount_head=head, mount_path=str(mount))

    blocking = ["C1_frozen_spec_digest", "C2_cache_replay_integrity",
                "C3_non_vacuity", "C4_determinism", "C5_metric_liveness",
                "C6_offline_no_network", "C9_shipped_hot_path"]
    blocking_ok = all(c["holds"] for c in controls if c["control"] in blocking)

    # ---- verdict ------------------------------------------------------------
    verdict = _verdict(
        blocking_ok, any_present,
        any(m["n_buried_any_arm"] for m in measurements),
    )

    spec_sha_after = sha256_file(spec_path)
    hyp_sha_after = sha256_file(repo / HYPOTHESIS_RELPATH)
    record = {
        "schema": SCHEMA,
        "run_id": run_id,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": utc_now(),
        "entry_point": ("python -m evaluation.fast_mvp_multilingual_counter_union_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "cache": {
            "path": CACHE_RELPATH,
            "manifest_sha256_nul": cache_nul,
            "manifest_sha256_colon": cache_colon,
            "pins": {"nul": CACHE_MANIFEST_NUL, "colon": CACHE_MANIFEST_COLON},
        },
        "product": {
            "arm": arm_name,
            "mount_head": head,
            "mount_path": str(mount),
            "shipped_hot_path": arm_name == "product.query.relevance.rerank_product_bundle",
        },
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "population": {
            "slugs": SLUGS,
            "languages": LANGUAGES,
            "counter_cells": "4 slugs x 3 languages = 12",
            "ground_truth": "frozen known_counter_ids (28 total)",
        },
        "prior_context_cited_not_rederived": {
            "counter_channel_language_reach": {
                "path": ACCEPTED_REACH_RELPATH,
                "sha256": accepted_sha,
                "sha_pin": ACCEPTED_REACH_SHA256,
                "role": "control C7 reproduction only",
            },
            "shipped_reranker_recall": {
                "path": ACCEPTED_RERANK_RELPATH,
                "sha256": sha256_file(repo / ACCEPTED_RERANK_RELPATH)
                if (repo / ACCEPTED_RERANK_RELPATH).is_file() else None,
                "sha_pin": ACCEPTED_RERANK_SHA256,
                "role": "cited; NOT re-run",
            },
        },
        "measurement": {
            "slugs": measurements,
            "n_slugs": len(measurements),
            "n_present_total": sum(m["n_present"] for m in measurements),
            "n_buried_any_arm_total": sum(m["n_buried_any_arm"] for m in measurements),
            "slugs_with_buried": [m["slug"] for m in measurements if m["n_buried_any_arm"]],
            "slugs_cross_language_fragile": [m["slug"] for m in measurements
                                             if m["cross_language_fragility"]],
        },
        "controls": controls,
        "verdict": {
            "verdict": verdict[0],
            "exit_code": verdict[1],
            "reason": verdict[2],
        },
        "pins": {
            "before": {"spec": spec_sha_before, "hypothesis": HYPOTHESIS_SHA256,
                       "cache_nul": cache_nul, "cache_colon": cache_colon},
            "after": {"spec": spec_sha_after, "hypothesis": hyp_sha_after},
            "ok": (spec_sha_before == spec_sha_after == SPEC_SHA256
                   and hyp_sha_after == HYPOTHESIS_SHA256),
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "network_calls": 0,
            "offline": True,
        },
        "claim_ceiling": (
            "Read-only measurement on the frozen 4-question/24-cell cached "
            "OpenCaseLaw population at k=20. It measures whether the SHIPPED "
            "product reranker, applied to the deduped FR/DE/IT counter-union "
            "pool and one user-language natural-language question, retains the "
            "known contrary/limiting authorities present in that pool. The "
            "union pool is an offline proxy for the product's three counter-"
            "intent texts. It does not measure baseline recall, the accepted "
            "per-language retrieval aperture, absolute retrieval quality, "
            "label soundness, jurist utility, serving readiness or any live "
            "network property (network_calls=0). It edits no frozen bar."
        ),
        "elapsed_seconds": round(time.time() - t0, 3),
        "out_path": str(Path("results/evaluation/fast_mvp_multilingual_counter_union_benchmark") / f"{run_id}.json"),
    }
    return verdict[1], record, _report(record)


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #
def _report(record: dict) -> str:
    v = record["verdict"]
    lines = [
        f"# FAST-MVP multilingual counter-authority union benchmark — run {record['run_id']}",
        "",
        f"**Verdict:** `{v['verdict']}` (exit {v['exit_code']})",
        "",
        f"{v['reason']}.",
        "",
        "## What was measured",
        "",
        "Per question: dedupe the FR + DE + IT counter cells into one union pool, then run",
        "the SHIPPED `product.query.relevance.rerank_product_bundle` over that union",
        "against each of the three user-language baseline questions and score the top-20.",
        "",
        f"Product mount `{record['product']['mount_head']}`; k={record['primary_k']}; "
        f"network_calls=0; cache manifest `{record['cache']['manifest_sha256_nul']}`.",
        "",
        "## Results",
        "",
        "| question | known | present | aperture-absent | buried (any arm) | fragile |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for m in record["measurement"]["slugs"]:
        lines.append(
            f"| {m['slug']} | {m['n_known']} | {m['n_present']} | "
            f"{m['n_aperture_absent']} | {m['n_buried_any_arm']} | "
            f"{'yes' if m['cross_language_fragility'] else 'no'} |")
    lines += ["", "### Per-arm product retention", "",
              "| question | arm | reached | buried |", "|---|---|---:|---|"]
    for m in record["measurement"]["slugs"]:
        for lang in record["population"]["languages"]:
            a = m["arms"][lang]
            lines.append(
                f"| {m['slug']} | {lang} | {a['n_reached']}/{m['n_present']} | "
                f"{a['n_buried']} |")
    lines += ["", "### Aperture decomposition (reported, cited to 39587184968)", ""]
    for m in record["measurement"]["slugs"]:
        if m["n_aperture_absent"]:
            lines.append(f"- **{m['slug']}**: {', '.join(m['union_pool']['aperture_absent'])}")
    lines += ["", "### Leave-one-language-out marginal contribution", ""]
    for m in record["measurement"]["slugs"]:
        parts = [f"{lang}:{len(m['union_pool']['leave_one_language_out'][lang])}"
                 for lang in record["population"]["languages"]]
        lines.append(f"- {m['slug']}: " + ", ".join(parts))
    lines += ["", "## Controls", "", "| control | holds | detail |", "|---|---|---|"]
    for c in record["controls"]:
        lines.append(f"| {c['control']} | {c['holds']} | {c['detail']} |")
    lines += ["", "## Claim ceiling", "", record["claim_ceiling"], ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# cli
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="48740534692")
    ap.add_argument("--out", default=None)
    ap.add_argument("--mount", default=None)
    ap.add_argument("--repo", default=str(REPO))
    args = ap.parse_args(argv)
    repo = Path(args.repo).resolve()
    out = Path(args.out) if args.out else (
        repo / "results/evaluation/fast_mvp_multilingual_counter_union_benchmark"
        / f"{args.run_id}.json")
    if not out.is_absolute():
        out = repo / out
    exit_code, record, report = measure(args.run_id, repo, args.mount)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
                   encoding="utf-8")
    report_path = (repo / "reports/evaluation"
                   / f"FAST_MVP_MULTILINGUAL_COUNTER_UNION_{args.run_id}.md")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(json.dumps(record["verdict"], indent=2))
    print(f"wrote {out}")
    print(f"wrote {report_path}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
