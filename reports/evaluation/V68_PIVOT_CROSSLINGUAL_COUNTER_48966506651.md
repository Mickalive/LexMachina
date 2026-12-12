# v68 PIVOT — cross-lingual counter-authority benchmark — run 48966506651

**Lane:** evaluation · **Direction:** v68 (item 2 PIVOT, option (a)) · **Mode:** FAST MVP (offline, network_calls=0)
**Verdict:** `CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY` (exit 1)
**Controls:** 10/11 pass; the one non-passing control is C8, `REPORTED_ONLY`
(frozen-cache duplicate alnum cores), which cannot favour either arm.
**Claim-bearing run:** `48966506651` · **Audit:** `PENDING_INDEPENDENT_AUDIT` (`accepted_as_evidence=false`)
**Product mount:** `/tmp/lex_accepted/product` @ `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`
(product cycle 48906470695 on top of accepted pointer `CYCLE_40284658455` / `7be4480e`).

---

## 1. The question this cycle had to answer

Cycle 48875118218 re-tested v68 item (2) and found it **not discriminating**:
on the served public surface no query changes its returned authority set, and
the served packet route is **vacuous** on 14 of 15 cells (only served 3+3 has a
counter candidate at all, with 3 counter ids rejected and 0 admitted, returning
0 of 2 known counter ids). Re-deriving the same missing predicate again is
forbidden by item (5), so the cycle proposed **PIVOT_WITHIN_MISSION, option
(a)**: move FR/DE/IT counter coverage to the already-frozen 24-cell retrieval
cache and test the one product behaviour that the existing FAST-MVP family had
never isolated — **cross-lingual pooling**.

The product serves a query in one language over a corpus that is not
language-partitioned. The open question is not "does it retrieve French
authority for a German query" in the abstract; it is: **does merging the
FR/DE/IT retrieval pools add reachable known counter authority, or does it
destroy the per-language authority the single-language path already reached?**

This is a genuine product capability question (the counter-authority leg of the
query-specific answer + counter-authority + visual-map product), it reuses the
accepted multilingual population and the accepted provenance/retrieval suite,
and it does **not** re-run the universal-174k geometry work.

## 2. What was frozen before execution

* Freeze-first commit `61d35e2b` (hypothesis + instrument + freeze record before
  any claim-bearing run).
* Hypothesis `evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_HYPOTHESIS_V1.json`
  sha256 `375b93c09416e2dbafa03346dffe6676c27df7e77dae409ab0297e017138c70f`
  (byte-identical across both amendments).
* Freeze `evaluation/V68_PIVOT_CROSSLINGUAL_COUNTER_48966506651_FREEZE_V1.json`,
  amended by `..._V1_1_AMENDMENT.json` (C11 AST scan) and
  `..._V1_2_AMENDMENT.json` (REPORTED_ONLY aggregation). The amendments change
  only control *implementation*; no population, arm, ground truth, k, metric,
  verdict or exit-code mapping changed.
* **Population:** 4 questions × 3 languages (fr, de, it) × the **baseline**
  channel = 12 own-arm measurements; the claim channel is baseline. The counter
  channel is descriptive only. 28 frozen `known_counter_ids` (9+6+4+9), applied
  identically to every arm; label soundness is not re-verified.
* **Arms** (shipped `product.query.relevance.rerank_product_bundle`, one
  deterministic TF-IDF rerank per arm):
  * `own(L)` = the frozen `(Q, baseline, L)` cell, reranked with L's own baseline
    query;
  * `multi(L)` = the union of `(Q, baseline, fr|de|it)`, deduped by decision-id
    alnum core in FR→DE→IT order, reranked once with L's own baseline query.
* **k:** 20 primary; 10 reported only.
* **H1:** on at least one question, `multi ∪ \ own ∪ ≠ ∅` (cross-lingual added reach).
* **H2:** on every question/language, `multi_reach ⊇ own_reach` (no cross-lingual burial).
* **Precedence:** vacuous → `CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY` →
  `PRODUCT_MISSES_CROSSLINGUAL_COUNTER_AUTHORITY` → `NO_CROSSLINGUAL_DELTA`.

Controls: C1 frozen spec digest, C2 raw sha rehash of all 24 cache files,
C3 non-vacuity (28 ids), C4 deterministic replay + rerank, C5 source validity,
C6 zero network, C7 pins unchanged before/after, C8 duplicate cores
REPORTED_ONLY, C9 metric liveness, C10 merged pool non-vacuous, C11 no forbidden
work (AST import/call scan, not prose).

Two pre-claim control defects were found and fixed post-freeze, disclosed in the
V1_1/V1_2 amendments, and their vacuous outputs preserved append-only
(`..._pre_amendment_c11_false_positive.json`,
`..._pre_amendment_v12_c8_blocking_false_positive.json`). The final execution is
the only claim-bearing record.

## 3. Result

Non-vacuous: known counter ids are present in the frozen pools (C3, C9, C10
pass). Under the shipped reranker:

* **H1 is false on every question.** No known counter id is reachable through
  the cross-lingual pool that is *not already reachable* by at least one
  per-language own arm. The `crosslingual_added_by_question` map is empty for
  all four questions.
* **H2 is false on 3 of 12 question/language cells.** Blind pooling moves a
  present, previously reached authority below rank 20:

| question | language | buried known counter id | own reach count | multi reach count | multi present |
|---|---|---:|---:|---:|---:|
| corporate-criminal-liability | fr | `bger_6B_7_2014` | 1 | 2 | 3 |
| business-judgment-rule | de | `zh_handelsgericht_HG120149` | 1 | 0 | 1 |
| petty-theft-dismissal | it | `bge_BGE_130_III_28` | 3 | 4 | 5 |

So the verdict is `CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY`. The failure is a
**redistribution, not a coverage gain**: at question level the union of all
per-language arms already reaches every id the cross-lingual pool reaches, while
the pool can drop a language-local hit. In two of the three burial cells the
multi arm reaches *more* ids than the own arm and still loses one; in
`business-judgment-rule/de` it loses the only French-language authority the
German query reached (`zh_handelsgericht_HG120149`) and reaches none.

The rent-default question is the clean null: no known counter id is present in
any of its baseline cells, so it contributes no reach under either arm (it is
carried in the population but cannot discriminate).

## 4. Reuse check (accepted multilingual / provenance suite)

The accepted suite `tests/evaluation/test_retrieval_benchmark.py`
(sha256 `558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be`)
was executed **unchanged** against the accepted mount:

```
PYTHONPATH=/tmp/lex_accepted/product:/tmp/lex_accepted/product/frontier/frontier-query-retrieval \
  python -m pytest -q tests/evaluation/test_retrieval_benchmark.py
→ 38 passed in 13.48s  (returncode 0)
```

Its published protocol digest `e1a0b18d23d18bd1aafe54a66329fd0b04cd6f95f794d3d0336e0d867af41b7e`
matched. Record: `results/evaluation/orchestration/48966506651_reused_accepted_retrieval_benchmark.json`.
This rules out a broken reuse base (FR/DE/IT population, id/URL validity,
duplicate handling, cached replay) as the explanation for the verdict.

## 5. Why this is not a re-derivation of closed work

| prior run | axis | finding | this run |
|---|---|---|---|
| 47065210832 | shipped reranker on the **counter channel** | 1 counter-cell recall loss (CAPH) | different channel: **baseline**, different axis: **language** |
| 47292473016 | merged **baseline ∪ counter** pool | blind merge buries counter authority | merges **fr ∪ de ∪ it** baseline pools; same failure *shape*, different population and product path |
| 47238138383 | counter plan reach in input order | (input-order, no rerank) | shipped rerank, cross-lingual arm |

The recurring pattern — **blind union of already-relevant pools degrades
counter-authority reach under the shipped reranker** — is now observed on two
independent axes (channel and language). That is corroboration, not duplication.

## 6. Evidence and reproduction

* Result: `results/evaluation/v68_pivot_crosslingual_counter/48966506651.json`
  (sha256 `results recorded in the commit`).
* Comparison: `results/evaluation/v68_pivot_crosslingual_counter/48966506651_COMPARISON.json`.
* Reuse record: `results/evaluation/orchestration/48966506651_reused_accepted_retrieval_benchmark.json`.
* Command:
  ```
  PYTHONPATH=/tmp/lex_accepted/product python -m evaluation.v68_pivot_crosslingual_counter_benchmark \
    --run-id 48966506651 \
    --out results/evaluation/v68_pivot_crosslingual_counter/48966506651.json \
    --product-root /tmp/lex_accepted/product
  ```
* Pins: spec `187b0e54…`, cache manifest `8e17b952…`, accepted suite
  `558e1f1b…`, mount `fe3e1030…`; hypothesis/spec/cache verified unchanged
  before and after execution (C7).

## 7. Product implication (no implementation claim)

The result falsifies the assumption that **adding the other language pools is a
free coverage win**. A product change that simply concatenates language corpora
must be rejected or constrained: either preserve each language's own top-k
before union (retention constraint) or fuse with an explicit per-language
retention guarantee. This cycle makes no claim that any such redesign works; it
only establishes that blind cross-lingual pooling does not add question-level
counter-authority reach on this frozen population and can bury it.

## 8. Status

`PENDING_INDEPENDENT_AUDIT`. `accepted_run_id` is **not** advanced (still
`40258497460`); the root state file keeps `continue_recommended=false` pending
audit. Negative result retained.
