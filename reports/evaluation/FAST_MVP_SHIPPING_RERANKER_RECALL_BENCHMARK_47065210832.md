# FAST-MVP SHIPPED-reranker recall@20 benchmark — run 47065210832 (direction v68)

- **Lane / run:** evaluation / 47065210832, direction v68, FAST MVP mode
- **Product mount:** `/tmp/lex_accepted/product` @ `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`
  (accept product cycle 40284658455; gate `results/audit/product/CYCLE_40284658455_GATE.json` PASS)
- **Freeze-first commit:** `97cd617a` (hypothesis, instrument, freeze, tests committed before the first claim-bearing execution)
- **Verdict:** `PRODUCT_FALSIFIED_RECALL_LOSS` — exit 1, `network_calls=0`, `failed_controls=[]`
- **Claim-bearing record:** `results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json`
  sha256 `cddc78a754e85c5d0594a80972f6b642cfcaafa3369063811f4d2d17b42138d0`
- **Comparison:** `.../47065210832_COMPARISON_47052569794.json` sha256 `b4a7a59d6517fbfb900318e2b5928fd483fee5674813172ec816464829dfb36f`
- **Audit status:** `PENDING_INDEPENDENT_AUDIT` (`accepted_as_evidence=false`)

## Why this cycle exists (a provenance defect in the recalled benchmark)

The recalled FAST-MVP recall benchmark (runs 40153908549 / 40261335674 / 47052569794)
reported `PRODUCT_FALSIFIED_RECALL_LOSS` and attributed three lost authorities to
“the product reranker”. Its product arm is `product.query.retrieval.retrieve`.
That function is **not on the shipped hot path**:

- the only imports of `product.query.retrieval` in the product package are
  `answer.py:17` (`tfidf_scores`, `tokenize`) and `adversarial_retrieval.py:78`
  (`tokenize`) — **no module imports or calls `retrieve`**;
- the shipped initial-map path calls
  `product/query/pipeline.py:941  product = rerank_product_bundle(product)`,
  i.e. `product.query.relevance.rerank_product_bundle`;
- `product/tests/test_v52_endgame_delivery.py:265` asserts the shipped function is
  `product.query.relevance.rerank_product_bundle`;
- the product already composes it offline in
  `product/diagnose_absent_ids.py:40` and `product/probe_absent_id_spans.py:137`.

So two of the three published losses were a measurement of dead code. This cycle
changes exactly one thing — the product ordering function becomes the shipped
reranker — and keeps the frozen spec, the 24 cached cells, the 9 authority +
28 counter ids, the `gates.alnum_core`/`row_cores` matching, input order
(OpenCaseLaw return order), k=20 primary / k=10 reported-only, and the same
success/falsification/vacuity rules. The population is reused byte-for-byte, so
the result is directly comparable to 47052569794.

## Method (frozen in `..._47065210832_HYPOTHESIS_V1.json`, sha256 `742f7695…`)

- 24 offline-replayed cells: 4 questions × 2 channels (baseline, counter) × 3 languages (fr, de, it).
- Input ordering = OpenCaseLaw return order (50 rows baseline / 30 counter).
- Product ordering = `rerank_product_bundle({"query", "query_variants": [], "decisions", "provenance": {}})` over a 1:1 product-decision view of the rows, preserving `_src_index`.
- Claim metric: `retention@20 = hits / |gt present in corpus|`; rule (a) no discriminating cell may lose retention, (b) micro-aggregate product hits ≥ input hits, (c) no language drop.
- Controls: C1 spec digest, C2 cache re-hash/alignment, C3 empty-ordering zeroes metric, C4 oracle reaches achievable ceiling, C5 non-vacuity (9 authority + 28 counter ids), C6 deterministic replay + rerank, C7a source validity (blocking), C7b duplicate cores (reported-only, known cache property). **7/8 passed; C7b is reported-only by design.**

## Result

10 of 24 cells discriminate (18 frozen gt id-cells present), same as the recalled run.

| aggregate (discriminating cells) | input | shipped reranker |
|---|---|---|
| hits @20 / present | **17 / 18** | **17 / 18** |
| retention @20 | 0.9444 | 0.9444 |
| baseline channel | 5 | **5** |
| counter channel | 12 | **12** |
| language leg fr | 4 | **3** (`holds=false`) |
| language leg de | 12 | **13** (`holds=true`) |
| language leg it | 1 | **1** (`holds=true`) |

**One cell loses a frozen authority:** `counter:petty-theft-dismissal:fr`
retention `1.0 → 0.6667`. The row `ge_gerichte_CAPH_107_2004` moves from input
rank **16** to shipped-reranker rank **22** (outside k=20). It is a cantonal
(Geneva) contrary authority, so the federal-only remote-head-recall backstop does
not cover it. Rules (a) and (c) fail on this cell/language; rule (b) holds.

## What changed vs the recalled arm (reported-only)

The only cell whose product-arm retention changed is `baseline:business-judgment-rule:de`:

- recalled dead helper: 2 present BJR authorities → 0 in top-20 (retention 0.0)
- shipped reranker: both present → moved to ranks **9** and **7** (retention 1.0)

The shipped reranker therefore **recovers the entire baseline business-judgment-rule
“loss”** previously attributed to the product. The FR petty-theft loss is unchanged:
it is a defect of the **shipped** reranker, not an artifact.

Net: the prior aggregate 15/18 was 17/18 on the shipped function; two of the
three named losses (`bger_4A_219_2015`, `bger_4A_603_2014`) are **not product
losses**. The surviving, real product defect is the FR petty-theft contrary
authority `ge_gerichte_CAPH_107_2004`.

## Reproducibility

A second execution from the committed freeze tree produced a structural record
identical to the committed one after stripping only `generated_at_utc`,
`numeric_environment`, `rerank_seconds` and the latency block
(`identical_excluding_timing=true`). C6 also passed within the run (two replays
and two reranks agreed). Spec and hypothesis digests are unchanged before/after
execution.

## Tests reused (offline, no network)

`PYTHONPATH=/tmp/lex_accepted/product python3 -m pytest <file> -q --tb=no`

| suite | passed | failed |
|---|---|---|
| `tests/evaluation/test_retrieval_benchmark.py` (accepted multilingual/provenance baseline, never edited) | 38 | 0 |
| `tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py` | 7 | 0 |
| `tests/evaluation/test_fast_mvp_shipping_reranker_recall_benchmark.py` (new) | 7 | 0 |
| `tests/evaluation/test_counter_evidence_quality_benchmark.py` | 7 | 0 |
| `tests/evaluation/test_mapping_free_recall_falsifier.py` | 24 | 0 |
| `tests/evaluation/test_post_repair_family_ca_falsifier_40258497460.py` | 13 | 1 |

The single failure is **expected pre-existing mount pin drift**: the 40258497460
hypothesis pins product head `5fb312e4…`; the accepted mount is now `7be4480e`
(advance already disclosed in the 47052569794 state block). It asserts the old
head, not a claim of this benchmark; no frozen artifact was edited.
Record: `results/evaluation/orchestration/47065210832_reused_tests.json`.

## Ordered-work status (unchanged)

- Item (1) bypass-clause correction: **DISCHARGED** (prior cycles).
- Item (2) conditional re-measure: **still NOT_YET_DISCRIMINATING** — the frozen
  15-member probe family remains **14/15** (11 offline rent-default + only **3**
  server-served post-repair bundles).
- Item (3) standing falsification record: **KEPT**; the benchmark of record is untouched.
- Item (4): report-only; not re-derived.
- Item (5): honoured — no frozen benchmark/D2/bypass diagnosis re-derivation, no
  universal-174k benchmark, no live OpenCaseLaw call.

## Claim ceiling

Exactly one relative claim on these 24 cached cells and frozen id sets at k=20:
the **shipped** reranker does or does not lose ground-truth authorities its own
input kept. It does not claim absolute retrieval quality, serving readiness,
jurist utility, calibrated uncertainty, answer correctness, or any live-retrieval
property. Corpus docs are `gates.row_text` (title+regeste+snippet) from the
per-cell OCL response, not the product’s unioned full-text pipeline. A PASS
would mean “no loss observed on the discriminating cells”, never “retrieval works”.
`human_gate_ready=false`, `machine_gate_ready=false`, `packet_admitted=false`.

## Hand-off

Core Product: the concrete open defect is the shipped reranker’s treatment of
`ge_gerichte_CAPH_107_2004` on `counter:petty-theft-dismissal:fr` (input rank 16 →
rank 22). The two BJR baseline rows previously reported as lost are recovered by
the shipped reranker and should not be carried forward as product defects.
