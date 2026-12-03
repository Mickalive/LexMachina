# FAST-MVP counter-authority loss attribution — run 47068475839 (direction v68)

- **Lane / run:** evaluation / 47068475839, direction v68, FAST MVP mode
- **Product mount:** `/tmp/lex_accepted/product` @ `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`
  (accept product cycle 40284658455; both halves of factory-wide requirement 4)
- **Freeze-first commit:** `c67e626a` (hypothesis, instrument, freeze, contract tests
  committed before the first claim-bearing execution)
- **Verdict:** `H1_FALSIFIED_LOCAL_ORDERING` — exit 1, `network_calls=0`,
  `failed_controls=[]`
- **Claim-bearing record:** `results/evaluation/fast_mvp_ca_loss_attribution_benchmark/47068475839.json`
- **Replication:** `.../47068475839_replication.json` (structurally identical after
  stripping timestamp/environment fields; `..._REPRODUCIBILITY.json`)
- **Audit status:** `PENDING_INDEPENDENT_AUDIT` (`accepted_as_evidence=false`)

## Why this cycle exists

The recorded FAST-MVP shipped-reranker recall benchmark (run 47065210832, result
sha256 `cddc78a7…`) found exactly **one** surviving product retention loss on the
frozen 24 cached OpenCaseLaw cells:

```
counter:petty-theft-dismissal:fr
ge_gerichte_CAPH_107_2004    input rank 16  ->  shipped-product rank 22    (k=20)
retention@20 1.0 -> 0.6667
```

The previous hand-off noted that CAPH is a **cantonal** contrary authority and that
the shipped remote-head-recall backstop is **federal-only** (`{bger, bge, bstger}`).
That observation is true, but it does **not** establish that the backstop causes the
loss. Before Product changes the reranker, evaluation must attribute the loss to a
mechanism. This cycle is a two-arm ablation on the **same frozen population**.

## Method (frozen in `..._47068475839_HYPOTHESIS_V1.json`, sha256 `a78b8b6f…`)

- Same 24 offline-replayed cells, same frozen spec (`187b0e54…`), same 24-file
  cache manifest (`8e17b952…`), same frozen GT id sets, same k=20.
- **Arm SHIPPED:** `product.query.relevance.rerank_product_bundle` with the
  accepted module defaults (`REMOTE_HEAD_RECALL_MAX_MOVED = 3`).
- **Arm NO-SPLICE:** the *same* function with
  `product.query.relevance.REMOTE_HEAD_RECALL_MAX_MOVED = 0` for the single call,
  restored in a `finally` block. No other constant, predicate, population or k
  changes. Product code is not edited.
- Per GT id: `input_rank`, `shipped_rank`, `no_splice_rank`, status, court class.
- Hypotheses frozen before execution:
  - **H1 (mechanism):** the federal splice is *necessary* for the CAPH loss —
    shipped rank ≥ 20 and no-splice rank < 20.
  - **H2 (collateral):** disabling the splice introduces no new product loss on
    any cell and does not reduce present-GT retention at k.
  - **H3 (class):** every shipped product loss is cantonal; none is federal.
- Verdict rule and exit codes frozen in the hypothesis; `NOT_MEASURED_VACUOUS`
  (exit 2) if the ablation is a no-op or the named loss is not reproduced.

## Result

| hypothesis | outcome |
|---|---|
| **H1 splice causal** | **FALSE** — CAPH is rank **22** in both arms |
| **H2 no collateral** | holds — retained present GT 16/16 in both arms; no new losses |
| **H3 cantonal class** | holds — the only product loss is `ge_gerichte_CAPH_107_2004` (cantonal); 0 federal losses |

Decisive detail on the losing cell:

- `counter:petty-theft-dismissal:fr` has **no splice movement at all** under the
  shipped arm (`shipped_splice_moved = []`). The splice is active on 11 of the 24
  cells elsewhere (e.g. `bger_4A_622_2010` 19→8, `bstger_BG.2016.5` 12→9), but on
  this cell it moves nothing.
- CAPH therefore goes from input rank 16 to product rank 22 **because of the local
  TF-IDF ordering**, not the splice. With the splice disabled it is still rank 22.
- The two present federal counter authorities on the same cell are boosted
  (`bge_124_III_25` 6→3, `bge_130_III_28` 2→0); the cantonal counter authority is
  demoted.

**The prior explanation is corrected:** the fact that the federal-only backstop
does not cover cantonal rows is not the cause of this loss. The cause is the local
legal TF-IDF score/order in `product/query/relevance.py`.

H2 also matters: disabling the federal splice changes the order on 11 cells but
causes **no GT retention loss** on this frozen population. That does not mean the
splice is useless (it is the accepted fix for earlier federal baseline legs); it
means this benchmark finds no retention cost to disabling it *here* and, more
importantly, no benefit to CAPH.

## Controls (9/9 passed)

`C1` frozen spec digest, `C2` 24-file cache manifest, `C8` product mount head +
reranker/retrieval source bytes, `C3` empty/oracle liveness, `C4` non-vacuity
(arms differ on ≥1 cell and the named loss is reproduced), `C5` determinism,
`C6` source validity, `C7` offline `network_calls=0`, and `C9` **the shipped arm
reproduces the committed 47065210832 product ranks on every frozen GT id
(0 mismatches)**. The last control is why this is an attribution of the recorded
loss, not a new measurement.

## Reproducibility

A second execution from the committed freeze tree produced a record structurally
identical after stripping only `generated_at_utc`, `numeric_environment` and the
two re-hash blocks (`identical_excluding_timing_and_environment=true`), with the
same verdict. Spec/hypothesis/prior-result/cache digests were unchanged before and
after execution.

## Tests reused (offline, no network)

`PYTHONPATH=/tmp/lex_accepted/product python -m pytest -q --tb=no <file>`

| suite | passed | failed |
|---|---|---|
| `tests/evaluation/test_retrieval_benchmark.py` (accepted multilingual/provenance baseline, **never edited**) | 38 | 0 |
| `tests/evaluation/test_fast_mvp_shipping_reranker_recall_benchmark.py` | 7 | 0 |
| `tests/evaluation/test_fast_mvp_ca_loss_attribution_benchmark.py` (new contract tests) | 8 | 0 |
| `tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py` | 7 | 0 |

Record: `results/evaluation/orchestration/47068475839_reused_tests.json`.
Run together: **60 passed, 0 failed**.

## Ordered-work status (unchanged)

- Item (1) bypass-clause correction: **DISCHARGED** (prior cycles).
- Item (2) conditional re-measure: **still NOT_YET_DISCRIMINATING** — the frozen
  15-member probe family remains 14/15; no synthetic stand-in and no full protocol.
- Item (3) standing falsification record: **KEPT**; the benchmark of record is
  untouched and was not re-run.
- Item (4): report-only; not re-derived.
- Item (5): honoured — no frozen benchmark/D2/bypass re-derivation, no
  universal-174k benchmark, no live OpenCaseLaw call.

## Claim ceiling

One causal-attribution claim on the frozen 24 cached cells and their frozen GT id
sets at k=20: disabling only the shipped federal remote-head-recall splice does or
does not remove the already-measured CAPH loss and does or does not cause
collateral retention losses on the same cells. It does **not** claim absolute
retrieval quality, live-network behaviour, serving readiness, jurist utility, or
any human-gate outcome; it edits no frozen bar/rubric/threshold/predicate/verdict
contract. `human_gate_ready=false`, `machine_gate_ready=false`,
`packet_admitted=false`, both DO-NOT-SERVE orders stand, `network_calls=0`.

## Hand-off

Core Product: the concrete open defect is **local TF-IDF ordering** in
`product/query/relevance.py` for the cantonal contrary authority
`ge_gerichte_CAPH_107_2004` on `counter:petty-theft-dismissal:fr` (input rank 16 →
product rank 22), **not** the federal remote-head-recall splice. Do not disable the
splice on this evidence: it changes 11 cells' order with no retention change here
but it is the accepted federal-baseline remedy. A cantonal-aware local
score/tie-break that does not displace a present counter-authority below k=20 is
the narrow repair indicated. Single-cell scope: this result does not generalise
beyond the frozen 24-cell population without a new pre-registered benchmark.
