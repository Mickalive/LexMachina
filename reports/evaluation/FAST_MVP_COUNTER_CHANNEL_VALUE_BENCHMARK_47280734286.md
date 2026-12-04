# FAST-MVP COUNTER-CHANNEL VALUE — run `47280734286`

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP
**Product mount:** `/tmp/lex_accepted/product` @ `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (unchanged before/after)
**Frozen spec:** `evaluation/retrieval_gate/frozen_retrieval_benchmark.json` @ `187b0e54…78ba72` (unedited)
**Cache:** `results/evaluation/retrieval_benchmark/cache` (24 files, manifest `8e17b952…f0047`, re-hashed)
**Artifacts:** hypothesis `68439ba8…e4336`, instrument `1753c8c5…c78ac`, freeze commit `bc4aec75` (committed before execution)

## Verdict

```
COUNTER_CHANNEL_ADDS_NET_REACH_AFTER_SHIPPED_RERANK   (exit 0)
```

The benchmark is **valid and non-vacuous**. After the **shipped** product reranker
is applied to **both** channels, the explicit counter-intent plan still reaches
frozen known contrary/limiting authority that the plain natural-language baseline
does not, on **3 of 4** questions (`rent-default` +2, `corporate-criminal-liability`
net swap +1, `petty-theft-dismissal` +1; `business-judgment-rule` 0), and it never
reaches fewer than baseline on any question. This is a narrow **channel-value**
result, not a product-acceptance result. The named counter-cell loss
(`ge_gerichte_CAPH_107_2004`, input rank 16 → product rank 22) **reproduces** and
is not cleared.

## Question

`47238138383` measured the counter plan in **input** order and applied the shipped
reranker only to baseline cells. `47065210832` applied the shipped reranker to
counter cells but only as per-cell retention. Neither answered the product-facing
composition question:

> After the shipped reranker runs on **both** channels, does the counter channel
> still reach more frozen known counter authority than the plain baseline on the
> same question — and how much of the input-order increment does the reranker
> erode?

## Metric (frozen in the hypothesis)

- `reach` = a frozen `known_counter_ids` entry is present and its rank under the
  cell's **order** is `< 20`.
- Ground truth = the spec's `known_counter_ids` (28 ids total), applied
  **identically to both channels** so the comparison is same-id. Label soundness
  is not re-verified here.
- Per question per channel: union over `fr,de,it` of reached ids.
- `incremental_reach_product = counter_product_union − baseline_product_union`
  (**verdict basis**).
- `incremental_reach_input` = the same under the input order (reported-only echo
  of `47238138383`).
- `erosion = |incremental_input| − |incremental_product|` (reported-only).
- `k=10` reported-only. Baseline top‑50 / counter top‑30; both ≥ k=20.

## Result table (`k=20`, per question)

| question | baseline input∪ | counter input∪ | input inc | baseline **product**∪ | counter **product**∪ | **product inc** | erosion |
|---|---:|---:|---:|---:|---:|---:|---:|
| rent-default | 0 | 2 | +2 | 0 | 2 | **+2** | 0 |
| corporate-criminal-liability | 3 | 3 | +1 (swap) | 3 | 3 | **+1 (swap)** | 0 |
| business-judgment-rule | 1 | 1 | 0 | 1 | 1 | **0** | 0 |
| petty-theft-dismissal | 3 | 5 | +3 | 5 | 5 | **+1 (swap)** | **2** |

Product increment sets:

- `rent-default`: `bge_BGE_117_II_415`, `zh_mietgericht_MB170006-L`
- `corporate-criminal-liability`: `so_gerichte_BKBES.2026.74` (baseline instead
  reaches `bger_6B_7_2014`; equal count 3 = 3)
- `business-judgment-rule`: ∅ (both reach only `zh_handelsgericht_HG120149`)
- `petty-theft-dismissal`: `bge_BGE_124_III_25` (baseline instead reaches
  `ar_gerichte_KG_ARGVP_2005_3462`; equal count 5 = 5)

### Erosion finding (reported-only, not the verdict)

On `petty-theft-dismissal` the counter plan's **input** top‑20 adds three ids over
baseline (`bge_BGE_124_III_25`, `bge_BGE_130_III_28`, `ge_gerichte_CAPH_107_2004`),
but after the shipped reranker only `bge_BGE_124_III_25` remains a counter-only
reach: `bge_BGE_130_III_28` becomes reachable from the baseline channel and
`ge_gerichte_CAPH_107_2004` is buried. Net counter increment on this question
therefore falls from **+3 to +1**. On the other three questions the reranker
changes no net increment.

### Named anchor (environment consistency, never gated)

`counter:petty-theft-dismissal:fr` contains `ge_gerichte_CAPH_107_2004`; its
**input** rank is 16 and its **product** rank is 22 at `k=20`. This reproduces the
PENDING `47065210832` loss and the PENDING `47068475839` local-ordering finding; it
is reported here, not re-derived as a new claim. Because the id is absent from the
baseline channel's reach, the product's merged top‑20 cannot recover it from
baseline either.

## Controls (9 / 10 blocking-pass; 1 REPORTED_ONLY)

| gate | pass | meaning |
|---|---|---|
| C1 frozen-spec digest | ✅ | `frozen.load_frozen()` + on-disk sha == pin |
| C2 cache raw-sha rehash | ✅ | 24/24 cells `200`, `from_cache`, body re-hash == recorded raw sha, rows aligned; cache manifest == freeze pin |
| C3 non-vacuity (counter) | ✅ | ≥1 known-counter id present in counter cells (28 known) |
| C4 determinism | ✅ | two replays identical; two shipped-reranker executions identical **on both channels** |
| C5 source-validity (blocking) | ✅ | accepted `gates.source_rows_valid` passes for all 4 questions |
| C6 offline / no network | ✅ | all 24 cells cache-served; benchmark `network_calls=0` |
| C9 metric liveness | ✅ | empty order reaches 0; present-first oracle reaches every present known-counter id per channel |
| C10 named anchor presence | ✅ | `CAPH` present in the anchor cell (ranks 16 → 22 reported) |
| C8 duplicates | ⚪ REPORTED_ONLY | frozen cache has duplicate alnum-core ids; affects both channels equally and cannot favour one side of a relative reach claim |
| C7 pins before/after | ✅ | spec + hypothesis sha and product mount head unchanged |

## Reproducibility

A second full execution is **identical** after stripping
`generated_at_utc` / `numeric_environment` / rehash / replay / cache-manifest
blocks (`47280734286_REPRODUCIBILITY.json`,
`identical_excluding_timing_environment_rehash=true`; same verdict).

Record file sha256: `27c2d855…48b11`.

## Reused test suites (all executed, none skipped)

`results/evaluation/orchestration/47280734286_reused_tests.json` — **73 executed /
73 passed / 0 failed**:

- new contract tests `test_fast_mvp_counter_channel_value_benchmark.py` — 13/13
- `test_fast_mvp_retrieval_recall_benchmark.py` — 7/7
- `test_fast_mvp_shipping_reranker_recall_benchmark.py` — 7/7
- `test_fast_mvp_ca_loss_attribution_benchmark.py` — 8/8
- accepted multilingual/provenance `test_retrieval_benchmark.py` — 38/38,
  protocol digest `e1a0b18d…41b7e` matched.

State integrity: `results/evaluation/state_integrity_gate/47280734286.json` —
`ALL_CHECKS_PASS` (11/11), including root/lane parity and `evidence_refs_n`.

**Environment disclosure:** the produce image lacked `numpy`/`scikit-learn`/`pytest`,
so an ephemeral venv was created under `/tmp/opencode/lexvenv` with
`numpy 2.5.5 / scikit-learn 1.9.1 / pytest 9.2.0` (matching the prior cycle's
recorded numeric environment). The **benchmark itself made zero network calls**;
only dependency installation used the network. Plain `pytest` was used, not the
no-pytest shim.

## Relationship to prior cycles (non-negotiable)

- `47065210832` (shipped-reranker retention, **PENDING audit**) is **not re-run**;
  its one surviving loss is reproduced only as the anchor rank (16 → 22).
- `47068475839` (loss attribution, **PENDING audit**) is **cited, not re-derived**;
  this cycle is consistent with its local-ordering attribution.
- `47238138383` (counter reach in input order, **PENDING audit**) is **not re-run**;
  its input increment is echoed reported-only, and its verdict is not upgraded or
  cleared.
- The accepted counter-channel honest negative `40111496300` is a different
  population/marker rule and is neither re-derived nor upgraded.

## What this does / does not prove (claim ceiling)

**Does:** on the frozen 24-cell cache at `k=20`, after the shipped reranker is
applied to both channels, the counter channel (a) never reaches fewer known
counter authorities than the baseline on any question, and (b) adds a same-id
counter-only reach on 3/4 questions; the reranker erodes the counter plan's net
increment from +3 to +1 on `petty-theft-dismissal`, with `CAPH` still buried.

**Does not:** absolute recall, label soundness, the product's live/adversarial
implementation, answer correctness, merged-bundle behaviour, jurist utility,
cluster/visual utility, live serving, packet admission, human/machine gate
readiness, or any serve verdict. No universal-174k/geometry rerun; no live
OpenCaseLaw call (`network_calls=0`); no frozen bar/rubric/threshold/predicate/
verdict edit.

## Hand-off

- **Core Product:** the counter *plan* still adds net reach after reranking, but
  the named cantonal counter authority `ge_gerichte_CAPH_107_2004` remains at
  product rank 22 on `counter:petty-theft-dismissal:fr` (input 16). The ranking
  defect is still the open product item; do not disable the federal
  remote-head-recall splice on this evidence.
- **Evaluation:** standing falsification kept; do not re-run the frozen retention
  bench at the unchanged head. The merged-bundle composition (baseline ∪ counter
  then rerank) is the next unmeasured FAST-MVP step if Product changes the
  merge/rerank path.
- **Audit:** this run is `PENDING_INDEPENDENT_AUDIT`; `accepted_as_evidence=false`.
  `accepted_run_id` remains `40258497460`.

## Posture

`packet_admitted=false` · `machine_gate_ready=false` · `human_gate_ready=false` ·
`owner_decision_required=false` · both DO_NOT_SERVE orders stand.
