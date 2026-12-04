# FAST-MVP COUNTER-AUTHORITY REACH — run `47238138383`

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP
**Product mount:** `/tmp/lex_accepted/product` @ `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (unchanged before/after)
**Frozen spec:** `evaluation/retrieval_gate/frozen_retrieval_benchmark.json` @ `187b0e54…78ba72` (unedited)
**Artifacts:** hypothesis `f2c93d27…ed816`, instrument `e13740f3…5ba1`, freeze `e1051d13` (committed before execution)

## Verdict

```
COUNTER_PASS_ADDS_INCREMENTAL_REACH_NO_RERANKER_LOSS   (exit 0)
```

The benchmark is **valid and non-vacuous**, the frozen explicit counter-intent query
plan **adds** frozen known contrary/limiting authority beyond the plain
natural-language baseline top‑20 on **3 of 4** questions, and the **shipped
reranker buries no returned known counter authority on any natural-language
baseline cell**. This is a narrow aperture-and-visibility result, **not** a
product-acceptance result; it does not clear the separate PENDING
counter-cell retention loss (see *Relationship to prior cycles*).

## Question

On the frozen 4‑question × `baseline|counter` × `fr|de|it` = 24 cached
OpenCaseLaw cells, at `k=20`:

1. Does the frozen counter-intent plan (**counter** channel) reach frozen
   known counter/limiting authority that the frozen plain natural-language
   plan (**baseline** channel) does not? (`H3`)
2. Does the explicit counter pass ever reach **fewer** such authorities than
   baseline? (`H2`)
3. On the natural-language baseline cells, does the **shipped** reranker
   (`product.query.relevance.rerank_product_bundle`) bury a known counter
   authority that its own input order kept in the top‑k? (`H1`)

## Metric (frozen in the hypothesis)

- `reach` = a frozen `known_counter_ids` entry is present and its rank under
  the cell's order is `< 20`; `present` = present at any rank.
- Per question: `baseline_reach_union` / `counter_reach_union` = union over
  `fr,de,it` of reached ids; `incremental_reach = counter − baseline`;
  `baseline_hidden = baseline_present_union − baseline_reach_union`.
- `reranker_baseline_counter_buried` = baseline input top‑k reach −
  shipped-reranker top‑k reach, per baseline cell.
- Frozen GT = the spec's `known_counter_ids` (28 ids total), applied to **both**
  channels; label soundness is not re-verified here. `k=10` is reported-only.

## Result table (`k=20`, per question)

| question | known GT | baseline reach∪ | counter reach∪ | incremental | baseline hidden | reranker buried |
|---|---:|---|---|---|---|---|
| rent-default | 9 | ∅ (0) | `bge_BGE_117_II_415`, `zh_mietgericht_MB170006-L` (2) | **+2** | `gr_gerichte_PKG_2010_20` | ∅ |
| corporate-criminal-liability | 6 | `bge_BGE_146_IV_68`, `bger_6B_7_2014`, `so_gerichte_STBER.2011.32` (3) | `bge_BGE_146_IV_68`, `so_gerichte_BKBES.2026.74`, `so_gerichte_STBER.2011.32` (3) | **+1** (net) | ∅ | ∅ |
| business-judgment-rule | 4 | `zh_handelsgericht_HG120149` (1) | `zh_handelsgericht_HG120149` (1) | 0 | ∅ | ∅ |
| petty-theft-dismissal | 9 | `bge_BGE_121_III_467`, `bge_BGE_138_I_113`, `so_gerichte_ZZ.1990.7` (3) | `bge_BGE_121_III_467`, `bge_BGE_124_III_25`, `bge_BGE_130_III_28`, `bge_BGE_138_I_113`, `ge_gerichte_CAPH_107_2004` (5) | **+3** | `ar_gerichte_KG_ARGVP_2005_3462`, `bge_BGE_130_III_28` | ∅ |

Notes:
- `corporate-criminal-liability` is an **equal-count swap**: baseline reaches
  `bger_6B_7_2014` (fr) that the counter plan does not, and the counter plan
  reaches `so_gerichte_BKBES.2026.74` (de) that baseline does not. Size check
  `H2` passes (3 ≥ 3), but the sets are not nested; both are reported.
- On `rent-default` the plain baseline reaches **zero** known counter
  authorities in top‑20 in any language, while the counter plan reaches two —
  the clearest incremental-signal question.
- `business-judgment-rule` is the only question with **no** incremental reach;
  both channels reach only `zh_handelsgericht_HG120149` (de).

## Controls (8 / 9 blocking-pass; 1 REPORTED_ONLY)

| gate | pass | meaning |
|---|---|---|
| C1 frozen-spec digest | ✅ | `frozen.load_frozen()` + on-disk sha == pin |
| C2 cache raw-sha rehash | ✅ | all 24 cells `200`, `from_cache`, body re-hash == recorded raw sha, rows aligned |
| C3 non-vacuity | ✅ | ≥1 known-counter id present (28 known, present across cells) |
| C4 determinism | ✅ | two replays identical; two shipped-reranker executions identical |
| C5 source-validity (blocking) | ✅ | accepted `gates.source_rows_valid` passes for all 4 questions |
| C6 offline / no network | ✅ | every cell cache-served; `network_calls=0` |
| C9 metric liveness | ✅ | empty order reaches 0; present-first oracle reaches every present known-counter id per channel |
| C8 duplicates | ⚪ REPORTED_ONLY | frozen cache has duplicate alnum-core ids; affects both channels equally, cannot favour one side of a relative reach claim |
| C7 pins before/after | ✅ | spec + hypothesis sha and product mount head unchanged |

A second full execution is **identical** to the primary after stripping
`generated_at_utc` / `numeric_environment` / rehash blocks
(`47238138383_REPRODUCIBILITY.json`, `identical_excluding_timing_and_environment=true`).

## Relationship to prior cycles (important, non-negotiable)

- **`47065210832`** (shipped-reranker retention) is **not re-run** here: the
  product head is unchanged, so a re-run would be zero-delta. Its one loss
  (`counter:petty-theft-dismissal:fr`, `ge_gerichte_CAPH_107_2004`, input rank 16
  → product rank 22 at `k=20`) **stands**.
- **`47068475839`** (loss attribution, **PENDING independent audit**) is cited,
  not re-derived. This cycle actually **corroborates** it: on
  `counter:petty-theft-dismissal:fr` the counter plan's **input** top‑20
  contains `ge_gerichte_CAPH_107_2004` (currently rank 16; not in top‑10,
  consistent), so the counter *aperture* surfaces the authority and the recorded
  **product counter-cell** demotion to rank 22 is a local-ordering effect, not a
  plan-aperture failure.
- This benchmark measures the **counter plan (input order)** and the reranker on
  **baseline** cells only. It does **not** measure the product's counter-cell
  reranking, so it neither upgrades nor clears `47065210832` / `47068475839`.
- It does **not** re-derive or upgrade the accepted counter-channel honest
  negative `40111496300` (3/9, 4/6, 1/4, 6/9) — that is a different population
  and marker rule.

## What this does / does not prove (claim ceiling)

**Does:** on the frozen 24-cell cache, the frozen counter-intent plan adds
frozen known counter-authority reach over the plain baseline on 3/4 questions,
counter never reaches fewer than baseline, and the shipped reranker buries no
returned known counter authority on natural-language baseline cells.

**Does not:** absolute recall, label soundness, live/serving behaviour, the
product's live adversarial implementation, the product's counter-cell reranking,
jurist utility, packet admission, human/machine gate readiness, or any serve
verdict. No universal-174k / geometry rerun; no live OpenCaseLaw call
(`network_calls=0`); no frozen bar/rubric/threshold/predicate/verdict edit.

## Hand-off

- **Evaluation:** standing falsification kept; do **not** re-run the frozen
  retention bench at the unchanged head. The open product loss remains the
  counter-cell local TF-IDF demotion handed to Core Product in `47068475839`.
- **Core Product:** the counter *plan* is not the bottleneck on these cells —
  it surfaces the authorities (including `CAPH` at input rank 16 on
  `counter:petty-theft-dismissal:fr`). Fix the local score/order for cantonal
  counter-authority; do not disable the federal remote-head-recall splice on
  this evidence.
- **Audit:** this run is `PENDING_INDEPENDENT_AUDIT`; `accepted_as_evidence=false`.
  `accepted_run_id` remains `40258497460`.

## Posture

`packet_admitted=false` · `machine_gate_ready=false` · `human_gate_ready=false` ·
`owner_decision_required=false` · both DO_NOT_SERVE orders stand.
