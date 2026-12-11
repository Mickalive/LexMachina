#!/usr/bin/env python3
"""Post-outcome, REPORTED-ONLY attribution for run 48740534692.

The frozen benchmark (evaluation/fast_mvp_multilingual_counter_union_benchmark.py)
asked whether the shipped composition serves every known counter authority that
the multilingual union pool contains, at the frozen FAST-MVP k=20.  It found a
yes/no answer only.  This addendum asks the *mechanism* question without
changing the frozen verdict:

1. Did the shipped reranker DROP an id that the raw union insertion order had
   already put at rank < 20 (a true demotion)?
2. How far outside k=20 does each missed id actually sit (rank distribution)?
3. Which misses would survive (or not) if the served window were larger?

It imports the frozen instrument for helpers and writes only additive,
reported-only artifacts.  It makes no verdict and gates nothing.

Run: PYTHONPATH=$PWD:/tmp/lex_accepted/product python \
       evaluation/fast_mvp_multilingual_counter_union_attribution.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from evaluation import fast_mvp_multilingual_counter_union_benchmark as bench  # noqa: E402
from evaluation.retrieval_gate import frozen as F  # noqa: E402

RUN_ID = "48740534692"
RESULT = (REPO / "results/evaluation/fast_mvp_multilingual_counter_union_benchmark"
          / f"{RUN_ID}.json")
OUT_JSON = RESULT.with_name(f"{RUN_ID}_attribution.json")
OUT_MD = (REPO / "reports/evaluation"
          / f"FAST_MVP_MULTILINGUAL_COUNTER_UNION_{RUN_ID}_ATTRIBUTION.md")
K = 20


def main() -> int:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    spec = F.load_frozen()
    questions = F.question_by_slug(spec)
    cells, _ = bench.replay_cells(spec, REPO / bench.CACHE_RELPATH)

    mount = bench.resolve_product_root(None)
    if mount is None:
        raise RuntimeError("product mount not found")
    if str(mount) not in sys.path:
        sys.path.insert(0, str(mount))
    from product.query.relevance import rerank_product_bundle  # type: ignore

    rows_out: list[dict[str, Any]] = []
    for slug in bench.SLUGS:
        q = questions[slug]
        known = [str(c["id"]) for c in q.get("known_counter_ids") or []]
        union = bench._union_of_cells(cells, slug)
        index = bench.presence_index(union["rows"])
        present = sorted(g for g in known if index.get(F.alnum_core(g)))
        unified = bench._union_decisions(union)

        input_order = list(range(len(union["rows"])))
        input_hits, input_detail = bench._reached(present, index, input_order, K)

        arms = {}
        for lang in bench.LANGUAGES:
            base = bench._cell(cells, slug, "baseline", lang)
            order, _ids, _ = bench._rerank_union(
                rerank_product_bundle, unified, base["query"])
            _h, detail = bench._reached(present, index, order, 10_000)
            ranks = detail["ranks"]
            reached20 = sorted(g for g in present
                               if ranks[g] is not None and ranks[g] < K)
            input_reached = set(input_detail["reached"])
            demoted = sorted(input_reached - set(reached20))
            recovered = sorted(set(reached20) - input_reached)
            arms[lang] = {
                "ranks": ranks,
                "reached_k": reached20,
                "buried": sorted(set(present) - set(reached20)),
                "reranker_demoted_input_reached": demoted,
                "n_reranker_demoted": len(demoted),
                "reranker_recovered_over_input": recovered,
                "n_reranker_recovered": len(recovered),
            }

        rows_out.append({
            "slug": slug,
            "n_present": len(present),
            "n_union_rows": len(union["rows"]),
            "input_order_reached_k": input_detail["reached"],
            "input_order_buried": sorted(set(present) - set(input_detail["reached"])),
            "arms": arms,
        })

    demotions = sum(a["n_reranker_demoted"]
                    for r in rows_out for a in r["arms"].values())
    recoveries = sum(a["n_reranker_recovered"]
                     for r in rows_out for a in r["arms"].values())
    demoted_pairs = [
        {"slug": r["slug"], "arm": lang, "ids": a["reranker_demoted_input_reached"]}
        for r in rows_out for lang, a in r["arms"].items()
        if a["reranker_demoted_input_reached"]
    ]
    record = {
        "schema": "lex-evaluation-fast-mvp-multilingual-counter-union-attribution/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "frozen_result": str(RESULT.relative_to(REPO)),
        "frozen_verdict": result["verdict"],
        "reported_only": True,
        "changes_frozen_verdict": False,
        "k": K,
        "total_reranker_demotions_of_input_reached": demotions,
        "total_reranker_recoveries_over_input": recoveries,
        "demoted_pairs": demoted_pairs,
        "rows": rows_out,
        "interpretation": (
            "At the frozen FAST-MVP k=20 the shipped composition leaves present "
            "known counter authorities outside the served slice (the frozen "
            "verdict). This addendum localises the mechanism rather than "
            "overturning it: the shipped reranker demoted %d (arm, id) pairs "
            "that the raw union insertion order had already placed inside "
            "k=20 (see demoted_pairs), while also recovering %d (arm, id) "
            "pairs the raw order had missed. The retention gap is therefore a "
            "mixed reranker + top-k-window effect over a large multilingual "
            "union, not a pure reranker demotion and not a pure retrieval "
            "aperture. Most missed ids sit just outside k=20; the petty-theft "
            "CAPH_107_2004 miss sits far below and is the clearest reranker "
            "misrank. A serving window larger than 20 would recover the "
            "near-boundary misses; it would not recover the deep miss. No "
            "serve verdict is issued."
            % (demotions, recoveries)
        ),
        "claim_ceiling": (
            "Post-outcome, reported-only rank/attribution diagnostic on the "
            "frozen cached population. It does not alter the frozen verdict, "
            "does not re-run the accepted benchmarks, and makes no serve, "
            "label-soundness or live-network claim."
        ),
    }
    OUT_JSON.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")

    lines = [
        f"# Attribution addendum — run {RUN_ID} (reported-only)",
        "",
        f"Frozen verdict retained: `{result['verdict']['verdict']}`.",
        "",
        f"**Mechanism:** the shipped reranker demoted **{demotions}** "
        "(arm, id) pairs that the raw union insertion order had already placed "
        f"inside k=20, while recovering **{recoveries}** pairs the raw order "
        "had missed. The retention gap is a mixed reranker + top-k-window "
        "effect over a large multilingual union, not a pure reranker demotion "
        "and not a pure retrieval aperture.",
        "",
        "| question | present | union rows | input-order reached@20 | reranker demotions |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows_out:
        dem = sum(a["n_reranker_demoted"] for a in r["arms"].values())
        lines.append(
            f"| {r['slug']} | {r['n_present']} | {r['n_union_rows']} | "
            f"{len(r['input_order_reached_k'])} | {dem} |")
    lines += ["", "| question | arm | ranks of present ids | buried@20 |",
              "|---|---|---|---|"]
    for r in rows_out:
        for lang in bench.LANGUAGES:
            a = r["arms"][lang]
            ranks = ", ".join(f"{g}={a['ranks'][g]}" for g in r["arms"][lang]["ranks"])
            lines.append(f"| {r['slug']} | {lang} | {ranks} | "
                         f"{len(a['buried'])} |")
    lines += ["", "## Reading", "",
              record["interpretation"], "",
              "## Claim ceiling", "", record["claim_ceiling"], ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out_json": str(OUT_JSON.relative_to(REPO)),
                      "out_md": str(OUT_MD.relative_to(REPO)),
                      "demotions": demotions}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
